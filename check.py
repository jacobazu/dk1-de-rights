"""Does the JAO token work, and what comes back for DK1-Germany? Prints counts and field names only, no data:
JAO's terms don't allow passing their data on, and the Actions log is public."""
import os
import sys

import requests

URL = "https://api.jao.eu/OWSMP"
TOKEN = os.environ.get("JAO_TOKEN")
if not TOKEN:
    sys.exit("JAO_TOKEN is not set")


def get(call, **params):
    r = requests.get(f"{URL}/{call}", params=params, headers={"AUTH_API_KEY": TOKEN}, timeout=60)
    print(f"{call} {params}: HTTP {r.status_code}")
    if not r.ok:
        print("  error:", r.text[:300])  # jao's error message, not data
        return None
    return r.json()


corridors = get("getcorridors") or []
print("corridors:", len(corridors), "| D1-DE listed:", "D1-DE" in str(corridors), "| DE-D1 listed:", "DE-D1" in str(corridors))
print("horizons:", get("gethorizons"))

# one 31-day window now, one in 2022 just after Energinet's own data stops; dates as in jao's guide
for corridor in ["D1-DE", "DE-D1"]:
    for start, end in [("2026-11-01", "2026-11-30"), ("2022-10-01", "2022-10-31")]:
        auctions = get("getauctions", corridor=corridor, fromdate=f"{start}-00:00:00", todate=f"{end}-23:59:59")
        if auctions:
            print(f"  {len(auctions)} auctions; fields: {sorted(auctions[0].keys())}")
            print("  horizons in the answer:", sorted({str(a.get("horizonName")) for a in auctions}))
