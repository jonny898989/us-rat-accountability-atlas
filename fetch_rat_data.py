#!/usr/bin/env python3
"""Holt oeffentliche 311-Rattenbeschwerden (Socrata Open Data) fuer den Rat Accountability Atlas.

Wiederholbar: einfach neu starten, holt die jeweils neuesten Datensaetze (sortiert nach Datum, gedeckelt).
Ausgabe:
  site/data/<slug>.csv   normalisierte Einzelmeldungen (Lat/Lon enthalten, sofern die Quelle sie liefert)
  site/data/cities.json  Metadaten je Stadt inkl. offizieller Gesamtzahl (count(*)) und Abdeckungsgrenzen
"""
import csv, json, os, sys, time, urllib.parse, urllib.request
import concurrent.futures as cf

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "docs", "data")
CAP = 30000  # Deckel je Stadt fuer die Einzelmeldungen (Map + CSV); Gesamtzahl steht in cities.json

# slug, Anzeigename, Bundesstaat, Einwohner (Naeherung, US Census 2023), Socrata-Domain, Dataset-ID,
# Socrata-where, Felder (id, created, closed, type, detail, status, address, lat, lon), URL, Breite/Grad
CITIES = [
    dict(slug="nyc", name="New York City", state="NY", pop=8258000,
         domain="data.cityofnewyork.us", ds="erm2-nwe9",
         where="complaint_type='Rodent'",
         sel="unique_key,created_date,closed_date,complaint_type,descriptor,status,incident_address,borough,latitude,longitude",
         fields=dict(id="unique_key", created="created_date", closed="closed_date", type="complaint_type",
                     detail="descriptor", status="status", address="incident_address", lat="latitude", lon="longitude"),
         url="https://data.cityofnewyork.us/Social-Services/311-Service-Requests-from-2010-to-Present/erm2-nwe9",
         note="NYC 311 'Rodent' (u. a. Rat Sighting, Rat Bite, Rat Sighting-Conditions)."),
    dict(slug="chicago", name="Chicago", state="IL", pop=2665000,
         domain="data.cityofchicago.org", ds="97t6-zrhs",
         where=None,
         sel="service_request_number,creation_date,type_of_service_request,status,street_address,zip_code,latitude,longitude",
         fields=dict(id="service_request_number", created="creation_date", closed=None, type="type_of_service_request",
                     detail=None, status="status", address="street_address", lat="latitude", lon="longitude"),
         url="https://data.cityofchicago.org/Service-Requests/311-Service-Requests-Rodent-Baiting-Historical/97t6-zrhs",
         note="Chicago 311 'Rodent Baiting/Rat Complaint' (historischer Datensatz; offene Faelle ohne Abschlussdatum)."),
    dict(slug="neworleans", name="New Orleans", state="LA", pop=384000,
         domain="data.nola.gov", ds="2jgv-pqrq",
         where="upper(request_type) like '%RODENT%' OR upper(request_reason) like '%RODENT%' OR upper(request_reason) like '%RAT%'",
         sel="service_request,request_type,request_reason,date_created,case_close_date,request_status,responsible_agency,final_address,latitude,longitude",
         fields=dict(id="service_request", created="date_created", closed="case_close_date", type="request_type",
                     detail="request_reason", status="request_status", address="final_address", lat="latitude", lon="longitude"),
         url="https://data.nola.gov/311/311-OPCD-Calls-2012-Present/2jgv-pqrq",
         note="New Orleans 311 an das Mosquito, Termite & Rodent Control Board."),
    dict(slug="cincinnati", name="Cincinnati", state="OH", pop=311000,
         domain="data.cincinnati-oh.gov", ds="gcej-gmiw",
         where="upper(sr_type_desc) like 'RATS%' OR upper(sr_type_desc) like '% RATS %' OR upper(sr_type_desc) like '%RATS IN%'",
         sel="sr_number,date_created,date_last_update,sr_type_desc,address,sr_status,neighborhood,latitude,longitude",
         fields=dict(id="sr_number", created="date_created", closed=None, type="sr_type_desc",
                     detail=None, status="sr_status", address="address", lat="latitude", lon="longitude"),
         url="https://data.cincinnati-oh.gov/311/Cincinnati-311-Non-Emergency-Service-Requests/gcej-gmiw",
         note="Cincinnati 311 RATTEN-Beschwerden (RATS, IN A BUILDING / OUTSIDE / SEWER / INFESTATION)."),
]


def get(url, tries=4):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "rat-accountability-atlas/1.0"})
            with urllib.request.urlopen(req, timeout=90) as r:
                return json.load(r)
        except Exception as e:  # Netz kann mitten im Lauf sterben
            last = e
            time.sleep(3 * (i + 1))
    raise last


def q(s):
    return urllib.parse.quote(s, safe="")


def count(d, ds, where):
    u = f"https://{d}/resource/{ds}.json?$select=count(*)"
    if where:
        u += "&$where=" + q(where)
    r = get(u)
    return int(r[0]["count"]) if r else 0


def fetch_city(c, cap=CAP):
    d, ds, where, f = c["domain"], c["ds"], c["where"], c["fields"]
    total = count(d, ds, where)
    order = f.get("created") or "1"
    u = (f"https://{d}/resource/{ds}.json?$select={c['sel']}&$order={q(order + " DESC")}&$limit={cap}"
         + ("&$where=" + q(where) if where else ""))
    rows = get(u)
    out = os.path.join(OUT, c["slug"] + ".csv")
    n = geo = 0
    dmin = dmax = None
    with open(out, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["city", "record_id", "created_date", "closed_date", "complaint_type", "detail", "status",
                    "address", "latitude", "longitude", "source_dataset"])
        for r in rows:
            lat = r.get(f["lat"]); lon = r.get(f["lon"])
            try:
                lat = float(lat); lon = float(lon)
                if not (-90 <= lat <= 90 and -180 <= lon <= 180) or (lat == 0 and lon == 0):
                    raise ValueError
                geo += 1
            except Exception:
                lat = lon = ""
            created = (r.get(f["created"]) or "")[:10]
            closed = (r.get(f["closed"]) or "")[:10] if f.get("closed") else ""
            if created:
                dmin = created if dmin is None or created < dmin else dmin
                dmax = created if dmax is None or created > dmax else dmax
            w.writerow([c["name"], r.get(f["id"], ""), created, closed, r.get(f["type"], ""),
                        r.get(f["detail"], "") if f.get("detail") else "", r.get(f["status"], "") or "",
                        r.get(f["address"], "") or "", lat, lon, ds])
            n += 1
    # Median Tage bis Abschluss aus dem Sample
    print(f"{c['slug']}: total={total} sample={n} mit_koordinaten={geo} zeitraum={dmin}..{dmax}", flush=True)
    return dict(slug=c["slug"], name=c["name"], state=c["state"], population=c["pop"], total_complaints=total,
                sample_records=n, sample_with_coords=geo, sample_from=dmin, sample_to=dmax,
                source_url=c["url"], dataset_id=ds, note=c["note"])


def main():
    os.makedirs(OUT, exist_ok=True)
    meta = []
    # groesste Staedte zuerst
    with cf.ThreadPoolExecutor(4) as ex:
        for m in ex.map(fetch_city, CITIES):
            meta.append(m)
    meta.sort(key=lambda m: -m["total_complaints"])
    with open(os.path.join(OUT, "cities.json"), "w", encoding="utf-8") as fh:
        json.dump(dict(generated=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                       note="total_complaints = offizielle Gesamtzahl der Quelle (Socrata count(*)); sample_records = die neuesten Einzelmeldungen, die Karte und CSV-Download enthalten.",
                       cities=meta), fh, indent=1)
    print("cities.json geschrieben:", [m["slug"] for m in meta], flush=True)


if __name__ == "__main__":
    main()
