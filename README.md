# NewsServer
A simple script to run news to my discord server

## Epic Games pokloni

Workflow `Epic Games Giveaways` proverava aktivne besplatne promocije jednom
nedeljno, četvrtkom u 18:00 po vremenu u Srbiji (`Europe/Belgrade`).
GitHub može da odloži zakazana pokretanja. Za praznične poklone koji se menjaju
svakog dana možeš ručno da pokreneš dodatnu proveru.

- Koristi postojeći `GAMING_DISCORD_WEBHOOK_URL` repository secret.
- Za poseban kanal dodaj `EPIC_DISCORD_WEBHOOK_URL` u
  **Settings → Secrets and variables → Actions**; on ima prednost.
- Bot čita Epic-ovu podrazumevanu listu promocija bez filtera za zemlju.
  Ponuda koju vidi konkretan nalog može da zavisi od regiona.
- Ručno pokretanje: **Actions → Epic Games Giveaways → Run workflow**.
- Prvo pokretanje objavljuje trenutno aktivne poklone; buduće i istekle
  promocije, kao i trajno free-to-play igre, ne objavljuje.
- Istorija uspešnih slanja čuva se u grani `epic-state`. Workflow mora imati
  dozvolu za pisanje u tu granu. Ne briši je ako želiš da sačuvaš istoriju.
- U retkom slučaju prekida posle Discord slanja, a pre čuvanja istorije,
  poruka može biti ponovljena. Neuspešno slanje se pokušava pri sledećem pokretanju.

Lokalna provera bez slanja i bez menjanja istorije (Python 3.11+, bez paketa):

```sh
python epic_games.py --dry-run
```
