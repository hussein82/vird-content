# vird-content

The public copy of **Vird**'s content (Hisn al-Muslim, the daily ayat, the cities, the Mushaf's Turkish and English
translations) for the Vird TV apps
(LG webOS, Samsung Tizen). The apps carry the content inside them and, when online, check here at most once a day
for a newer version.

- Served by GitHub Pages: `https://hussein82.github.io/vird-content/v1/manifest.json`
- **Do not edit the files here by hand.** The source is the private repo `hussein82/Vird`
  (`app/src/main/assets/`). The workflow `sync.yml` checks it every hour and publishes any change.
- Every file is published exactly as in Vird, so all the apps show the same thing (16 Dec 2026). The only field left
  out is the Android app's licensed mushaf font (`q`, `qf` in ayat.json); `tools/publish.py` stops if anything else differs.
- `v1/manifest.json` holds the content version, the minimum app version that reads it, and a SHA-256 for each file.
  The apps accept a file only if its hash matches.
- A change in the files' structure that older apps cannot read goes to a new folder (`v2/`), leaving `v1/` as it is.

## Privacy policy and terms

- `https://hussein82.github.io/vird-content/privacy/` and `/terms/` (31 Dec 2026): Vird's official pages, so that they
  do not depend on a domain. Google Play links to the first: **never delete, rename or make this repo private.**
- The source is `store/privacy/` and `store/terms/` in Vird; `sync.yml` does not copy them, so copy them here after a change.

## Setup (once)

1. **Pages:** Settings → Pages → Source: *Deploy from a branch*, Branch: `main`, folder `/ (root)`.
2. **Token:** create a fine-grained personal access token (Settings → Developer settings → Fine-grained tokens):
   repository access *Only select repositories* → `hussein82/Vird`; permission *Contents: Read-only*.
   Then in this repo: Settings → Secrets and variables → Actions → *New repository secret*, name `VIRD_READ_TOKEN`.

GitHub pauses hourly workflows in a public repo after 60 days without a commit; re-enable it from the Actions tab
(or run it by hand) if the content has not changed for that long.

## Sources

- Hisn al-Muslim: hisnmuslim.com; Turkish: Hısnu'l-Müslim Türkçe tercümesi.
- Quran text: King Fahd Complex (KFGQPC Uthmanic Hafs 3.0, via quran-text, CC BY 4.0).
- Translations of the meanings: QuranEnc.com, published unchanged: `english_saheeh` (Saheeh International) and
  `turkish_shahin` (Diyanet Vakfı); their versions are in `v1/quran/sources.json`.
- Cities: GeoNames (CC BY 4.0).
