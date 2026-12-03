"""Data map: per month, what Energinet's DK1-Germany auction data holds, Jul 1999 to Sep 2022.
No payouts or spreads here, those come after RULES.md. Writes results/datamap.csv."""
import time
from pathlib import Path

import pandas as pd
import requests

API = "https://api.energidataservice.dk/dataset"


def eds(dataset, **params):
    for _ in range(4):
        r = requests.get(f"{API}/{dataset}", params={"limit": 0, **params}, timeout=600)
        if r.status_code == 429:  # rate limit, they ask for 5 min
            time.sleep(310)
            continue
        r.raise_for_status()
        return pd.DataFrame(r.json()["records"])
    raise RuntimeError(f"{dataset}: still rate limited")


old = eds("CapacityauctionDK1", start="1999-07-01", end="2022-01-01")
new = eds("CapacityAuction", start="2021-01-01", end="2022-10-01", filter='{"PriceArea":["DK1"]}')
prices = eds("Elspotprices", start="1999-07-01", end="2022-10-01", filter='{"PriceArea":["DK1","DE"]}',
             columns="HourDK,PriceArea,SpotPriceEUR")

for d in (old, new, prices):
    d["month"] = pd.to_datetime(d["HourDK"]).dt.to_period("M")

# 2021 is in both auction datasets, the newer one has gaps: check they agree where both have it, old one to 2021
cols = ["MonthlyAuctionConRentEUR", "YearlyAuctionConRentEUR", "SoldExportCapacity", "SoldImportCapacity"]
overlap = (old.groupby("month")[cols].sum() - new.groupby("month")[cols].sum()).abs().max()
print("2021 months in the newer dataset:", new.loc[new["month"] <= pd.Period("2021-12", "M"), "month"].nunique())
auction = pd.concat([old, new[new["month"] >= pd.Period("2022-01", "M")]])

# export = DK1 to Germany, import = Germany to DK1 (export is stored as a negative number)
auction["to_de"] = auction["SoldExportCapacity"].abs()
auction["to_dk1"] = auction["SoldImportCapacity"].abs()

g = auction.groupby("month")
m = pd.DataFrame({
    "hours": g.size(),
    "to_de_mw_median": g["to_de"].median(),
    "to_dk1_mw_median": g["to_dk1"].median(),
    "to_de_hours_sold": g["to_de"].apply(lambda s: (s > 0).sum()),
    "to_dk1_hours_sold": g["to_dk1"].apply(lambda s: (s > 0).sum()),
    "mw_changes": g[["to_de", "to_dk1"]].apply(lambda x: len(x.drop_duplicates()) - 1),
    "monthly_rent_eur": g["MonthlyAuctionConRentEUR"].sum(min_count=1),
    "yearly_rent_eur": g["YearlyAuctionConRentEUR"].sum(min_count=1),
})
# a price per direction is only known when one way sold nothing all month
m["only_to_de"] = (m["to_de_hours_sold"] > 0) & (m["to_dk1_hours_sold"] == 0)
m["only_to_dk1"] = (m["to_dk1_hours_sold"] > 0) & (m["to_de_hours_sold"] == 0)

p = prices.dropna(subset=["SpotPriceEUR"]).groupby(["month", "PriceArea"]).size().unstack(fill_value=0)
m["dk1_price_hours"] = p.get("DK1", 0)
m["de_price_hours"] = p.get("DE", 0)
m = m.fillna({"dk1_price_hours": 0, "de_price_hours": 0})
m["prices_complete"] = (m["dk1_price_hours"] >= m["hours"] - 1) & (m["de_price_hours"] >= m["hours"] - 1)
# before 2007 the income columns are 0 even when MW were sold, so income is unknown there
m["income_known"] = (m["monthly_rent_eur"].fillna(0) + m["yearly_rent_eur"].fillna(0)) > 0

Path("results").mkdir(exist_ok=True)
m.reset_index().to_csv("results/datamap.csv", index=False)

sold = (m["to_de_hours_sold"] > 0) | (m["to_dk1_hours_sold"] > 0)
print("months:", len(m), m.index.min(), "to", m.index.max())
print("2021 overlap, largest monthly difference:", overlap.round(2).to_dict())
print("months with any MW sold:", sold.sum(), "| both ways:", (sold & ~m["only_to_de"] & ~m["only_to_dk1"]).sum())
print("only DK1 to DE:", m["only_to_de"].sum(), "| only DE to DK1:", m["only_to_dk1"].sum())
print("months with complete DK1 and DE prices:", m["prices_complete"].sum(),
      "| first DE price month:", m.index[m["de_price_hours"] > 0].min())
ok = m["prices_complete"] & m["income_known"]
m["usable"] = sold & ok
m.reset_index().to_csv("results/datamap.csv", index=False)
print("months with income known:", m["income_known"].sum(), "| first:", m.index[m["income_known"]].min())
print("usable per direction (one way sold, prices and income known):",
      (m["only_to_de"] & ok).sum(), "to DE,", (m["only_to_dk1"] & ok).sum(), "to DK1")
print("usable for the combined check (any MW sold, prices and income known):", m["usable"].sum(),
      "|", m.index[m["usable"]].min(), "to", m.index[m["usable"]].max())
