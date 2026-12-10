# Skidsök – första versionen

En sajt som samlar begagnad skid- och snowboardutrustning på ett ställe. Version 1 hämtar
aktiva annonser från Traderas officiella API (kategorin Alpint) och visar dem med filter för
kategori, pris och längd. Varje annons länkar till Tradera, där köpet sker.

## Vad som finns i mappen

| Fil | Vad den gör |
|---|---|
| `scripts/kategorier.py` | Skidsöks egna kategorier och underkategorier. Lägg till sökord här om något hamnar fel. |
| `scripts/fetch_tradera.py` | Hämtar annonser från Tradera och sparar dem i `site/data.json`. Behöver inga extra paket. |
| `site/index.html` | Själva sajten: sökruta, filter, sortering och annonskort. |
| `.github/workflows/uppdatera.yml` | Får GitHub att hämta nya annonser varje timme och publicera sajten gratis. |
| `.env.example` | Mall för dina nycklar. |
| `test/mock_api.py` | Låtsas-API för att testa utan riktiga nycklar. |

## 1. Testa på din dator

1. Installera Python 3.10 eller senare: https://www.python.org/downloads/
2. Kopiera `.env.example` till en ny fil som heter `.env` och fyll i applikations-id och nyckel från Traderas Developer Center.
3. Öppna en terminal i mappen och kör:

   ```
   python scripts/fetch_tradera.py
   cd site
   python -m http.server 8000
   ```

4. Öppna http://localhost:8000 i webbläsaren.

## 2. Publicera gratis på GitHub Pages

1. Skapa ett nytt repo på GitHub, till exempel `skidsok`, och ladda upp mappen. Filen `.env` följer inte med.
   Obs: GitHub Pages är gratis för publika repon. Koden syns då, men nycklarna gör det inte.
2. I repot: **Settings → Secrets and variables → Actions → New repository secret**. Lägg till
   `TRADERA_APP_ID` och `TRADERA_APP_KEY`.
3. **Settings → Pages → Source:** välj **GitHub Actions**.
4. **Actions → Uppdatera annonser och publicera → Run workflow**. Efter någon minut finns sajten på
   `https://<ditt-användarnamn>.github.io/skidsok/`, och den uppdateras sedan varje timme.

## Regler från Tradera att följa

- Hämta bara via API:et, aldrig genom att skrapa tradera.com.
- Länka varje annons till Tradera och ange Tradera som källa (görs redan i sidfoten och på korten).
- Använd inte annonserna för att träna AI-modeller.
- Gränsen är 10 000 anrop per dygn och metod. En körning använder ungefär 15 anrop.

## Nästa steg

1. Bevakningar: "säg till när ... dyker upp", med notis i mobilen.
2. Egna annonser från privatpersoner och butiker.
3. Sidor per märke och modell, så att sajten hittas på Google.
4. Fler källor när avtal finns, och sedan Norden.

## Nya produkter från skidbutiker (provision)

`scripts/fetch_feeds.py` hämtar butikernas produktflöden från affiliatenätverk och lägger in skid- och snowboardprodukterna bredvid de begagnade annonserna. Länkarna i flödena innehåller din affiliatekod, så köp via Skidsök ger provision.

1. Skapa ett publisher-konto hos Awin, Partner-ads och/eller Adtraction och ansök till butikernas program (t.ex. AktivVinter, Blue Tomato, Outnorth).
2. När du är godkänd: kopiera flödes-URL:en (Awin: *Create-a-Feed*, CSV · Partner-ads: produktfeed, XML · Adtraction: Google Shopping-XML).
3. Lägg in alla flöden som en enda GitHub-hemlighet med namnet `FEEDS`:

```json
[
  {"name": "AktivVinter", "url": "FLÖDES-URL", "format": "partnerads"},
  {"name": "Blue Tomato", "url": "FLÖDES-URL", "format": "awin"},
  {"name": "Butik X", "url": "FLÖDES-URL", "format": "google"}
]
```

Saknas `FEEDS` hoppar steget över sig självt. Ett trasigt flöde stoppar inte de andra.
