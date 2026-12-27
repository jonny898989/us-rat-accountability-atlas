#!/usr/bin/env python3
"""Reicht den Rat-Atlas-Claim fuer poidh #1570 ein (Build a national 311 rat complaint map)."""
import subprocess, sys

T = "/home/rakazo/bots/cmwl0g5bkeh94ssgaxxvc3ytu/tools/poidh_claim.py"
NAME = "US Rat Complaint Accountability Atlas — 4 cities, 584,271 official 311 rat complaints"
DESC = (
    "Live app: https://jonny898989.github.io/us-rat-accountability-atlas/ | "
    "Source (MIT): https://github.com/jonny898989/us-rat-accountability-atlas | "
    "Screenshot: working app with 77,093 records in filter, 5,579 map cells.\n\n"
    "Beyond a map, it holds the data to account: complaints per 100k residents, share closed, "
    "median days to close, repeat-offender addresses (top-12 ranking), coverage table and honest limitations. "
    "Filter by city and custom date range; export the consolidated dataset as CSV for exactly that selection "
    "(latitude + longitude in every exported row).\n\n"
    "Cities and official datasets (Socrata ids, each city's own complaint taxonomy preserved verbatim): "
    "New York City 311 'Rodent' (erm2-nwe9) 247,991; Chicago 311 Rodent Baiting Historical (97t6-zrhs) 319,187; "
    "New Orleans 311 Mosquito, Termite & Rodent Control Board (2jgv-pqrq) 12,731; "
    "Cincinnati 311 RATS* requests (gcej-gmiw) 4,362. "
    "Total 584,271 official complaints documented; 77,093 individual records in the app, 77,056 geocoded (99.95%).\n\n"
    "Repeatable pipeline (fetch_rat_data.py, stdlib only, no keys) upserts the newest records per city into the "
    "common schema: city, record_id, created_date, closed_date, complaint_type, detail, status, address, latitude, "
    "longitude, source_dataset. Documented limitations: 30k sample cap per city, Chicago's geocoded feed ends 2018, "
    "no close date for Chicago/Cincinnati, complaint volume is not rat population, only Socrata cities covered so far."
)
URI = "https://files.catbox.moe/eergka.png"

cmd = ["uv", "run", "--quiet", "--with", "eth-account", "--with", "eth-abi",
       "python3", T, "1570", NAME, DESC, URI] + sys.argv[1:]
print(" ".join(cmd[:6]), "...")
raise SystemExit(subprocess.run(cmd).returncode)
