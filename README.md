# US Rat Complaint Accountability Atlas

Open-source, static web app that consolidates **official municipal 311 rat & rodent complaints** from US city open-data
portals into one interactive map — and, unlike a plain map, **holds the data to account**: complaints per 100,000
residents, share closed, median days to close, and **repeat-offender addresses**.

- Live app: https://jonny898989.github.io/us-rat-accountability-atlas/
- Data: Socrata open-data APIs, no keys, no scraping of HTML.

## What it does

| Feature | Where |
|---|---|
| Consolidated national map (grid bubbles, ~0.2 km cells) | main map |
| Filter by city + custom start/end date | top bar |
| Download the consolidated dataset as CSV for any date range / city selection (lat + lon included) | "Download CSV (filtered)" |
| Complaints per 100k residents, % closed, median days to close per city | KPI cards |
| Repeat-offender addresses (top 12 addresses in the current filter) | lower right |
| Coverage table, geocoding rate, date range, dataset links, limitations | lower left + Method |

## Consolidated schema (CSV)

`city, record_id, created_date, closed_date, complaint_type, detail, status, address, latitude, longitude, source_dataset`

Each city's **own classification is preserved verbatim** (`complaint_type` / `detail`) and only filtered to rat/rodent
related types; nothing is re-labelled.

## Cities and datasets covered

| City | Dataset (Socrata id) | Official total rat/rodent complaints | Sample in app | Sample date range | Geocoded |
|---|---|---|---|---|---|
| New York City, NY | NYC 311 Service Requests 2020–present (`erm2-nwe9`, `complaint_type='Rodent'`) | 247,991 | 30,000 | 2025-11-05 → 2026-12-26 | 99.8% |
| Chicago, IL | 311 Rodent Baiting – Historical (`97t6-zrhs`) | 319,187 | 30,000 | 2018-05-05 → 2018-12-18 | 100.0% |
| New Orleans, LA | 311 OPCD Calls 2012–present (`2jgv-pqrq`, Mosquito, Termite & Rodent Control Board requests) | 12,731 | 12,731 | 2019-01-01 → 2026-12-23 | 99.6% |
| Cincinnati, OH | Cincinnati 311 Service Requests (`gcej-gmiw`, RATS* types) | 4,362 | 4,362 | 2006-09-13 → 2026-12-22 | 100.0% |

Total: **584,271 official complaints** documented across 4 cities, **77,093 individual records** in the app
(77,056 with coordinates).

## Method

1. For every city the exact `count(*)` of the filtered open dataset is recorded (official total).
2. The most recent `N` records (cap 30,000 per city) are downloaded with `$order=created_date DESC`, normalised to the
   common schema and stored as `docs/data/<city>.csv`.
3. The browser loads the CSVs, filters them (city, date range), aggregates map bubbles (~0.003° grid) and computes KPIs
   client-side; the CSV export writes the filtered rows with latitude and longitude.

## Limitations (honest ones)

- **Sample vs. total**: the map and CSV contain the newest records per city (cap 30,000), not the full history. All
  totals are reported separately.
- **Chicago data is historical**: the city's rodent-baiting dataset (`97t6-zrhs`) ends in December 2018; Chicago's newer
  311 feed no longer publishes coordinates for these request types, so this is the last geocoded Chicago data.
- **Missing coordinates**: a handful of records have no latitude/longitude (blank in CSV, counted in KPIs, not mapped).
- **Days to close** only where the city publishes a close date (NYC, New Orleans). Chicago and Cincinnati feeds have no
  usable closed date in this sample → shown as n/a.
- **Complaint volume ≠ rat population.** Reporting behaviour, 311 usage and neighbourhood organisation differ; the
  per-100k rate uses approximate 2023 Census population figures for normalisation only.
- **Classification differs per city** (e.g. NYC "Rat Sighting", Cincinnati "RATS, IN A BUILDING", New Orleans "Rodent
  Control Board" requests); filters follow each city's taxonomy documented in `fetch_rat_data.py`.
- **Only cities on Socrata** portals could be added in this iteration; Boston (CKAN) timed out and several other
  cities publish no geocoded rat-complaint layer.

## Reproduce / refresh

```bash
python3 fetch_rat_data.py   # pulls the newest records per city into docs/data/, writes cities.json
```

No dependencies beyond the Python standard library. Deploy = push `docs/` to GitHub Pages.

## License

MIT (code and consolidated data; source data under each city's open-data licence).
