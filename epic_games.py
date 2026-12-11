"""Send active Epic giveaways to Discord, remembering successful deliveries."""

import argparse
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode, quote
from urllib.request import Request, urlopen


API = "https://store-site-backend-static.ak.epicgames.com/freeGamesPromotions"


def request_json(url, payload=None):
    data = json.dumps(payload).encode() if payload is not None else None
    request = Request(
        url, data=data,
        headers={"User-Agent": "NewsServer-Epic/1.0", "Content-Type": "application/json"},
    )
    try:
        with urlopen(request, timeout=30) as response:
            body = response.read()
            return json.loads(body) if body else None
    except HTTPError as error:
        # Do not expose the webhook token through exception URLs.
        raise RuntimeError(f"HTTP {error.code} from remote service") from None


def parse_date(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def active_giveaways(data, now):
    for game in data["data"]["Catalog"]["searchStore"]["elements"]:
        price = (game.get("price") or {}).get("totalPrice") or {}
        # Some giveaways have a separate catalog offer with a zero list price.
        if price.get("discountPrice") != 0:
            continue
        promotions = game.get("promotions") or {}
        for group in promotions.get("promotionalOffers", []):
            for offer in group.get("promotionalOffers", []):
                discount = offer.get("discountSetting", {})
                if discount.get("discountPercentage") != 0:
                    continue
                start, end = parse_date(offer["startDate"]), parse_date(offer["endDate"])
                if start <= now < end:
                    key = f'{game["namespace"]}:{game["id"]}:{offer["startDate"]}'
                    yield key, game, end


def discord_payload(game, end):
    mappings = game.get("offerMappings") or game.get("catalogNs", {}).get("mappings") or []
    slug = next((item["pageSlug"] for item in mappings if item.get("pageSlug")), None)
    slug = slug or game.get("productSlug") or game.get("urlSlug")
    url = ("https://store.epicgames.com/en-US/p/" + quote(slug, safe="/")
           if slug else "https://store.epicgames.com/en-US/free-games")
    embed = {
        "title": game["title"][:256],
        "url": url,
        "description": (
            "🎁 **Besplatno na Epic Games Store-u!**\n"
            "Preuzmi tokom promocije i zadrži u biblioteci.\n\n"
            f"Ponuda traje do <t:{int(end.timestamp())}:F> "
            f"(<t:{int(end.timestamp())}:R>).\n\n[Preuzmi igru]({url})"
        ),
        "color": 3066993,
        "footer": {"text": "Epic Games • dostupnost zavisi od regiona"},
    }
    image = next((image["url"] for image in game.get("keyImages", [])
                  if image.get("type") == "OfferImageWide" and image.get("url")), None)
    if image:
        embed["image"] = {"url": image}
    return {"embeds": [embed], "allowed_mentions": {"parse": []}}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    webhook = os.environ.get("EPIC_DISCORD_WEBHOOK_URL") or os.environ.get("GAMING_DISCORD_WEBHOOK_URL")
    if not args.dry_run and not webhook:
        raise RuntimeError("Set EPIC_DISCORD_WEBHOOK_URL or GAMING_DISCORD_WEBHOOK_URL")
    state_path = Path(os.environ.get("EPIC_STATE_FILE", ".epic-state/sent.json"))
    sent = json.loads(state_path.read_text(encoding="utf-8")) if state_path.exists() else {}
    if not isinstance(sent, dict):
        raise ValueError("Invalid Epic state file")
    country = os.environ.get("EPIC_COUNTRY", "RS")
    data = request_json(API + "?" + urlencode({
        "locale": "en-US", "country": country, "allowCountries": country,
    }))
    count = 0
    for key, game, end in active_giveaways(data, datetime.now(timezone.utc)):
        if key in sent:
            continue
        payload = discord_payload(game, end)
        if args.dry_run:
            print(json.dumps(payload, ensure_ascii=False))
            continue
        separator = "&" if "?" in webhook else "?"
        request_json(webhook + separator + "wait=true", payload)
        sent[key] = {"title": game["title"], "end": end.isoformat()}
        state_path.parent.mkdir(parents=True, exist_ok=True)
        temporary = state_path.with_suffix(".tmp")
        temporary.write_text(json.dumps(sent, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        temporary.replace(state_path)
        count += 1
    print(f"Sent {count} new giveaway notifications.")


if __name__ == "__main__":
    main()
