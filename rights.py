"""Were DK1-Germany rights sold for less than they paid out? Tests as in RULES.md (4 Dec 2026).
Writes results/monthly.csv and results/tests.json."""
import json
import math
import time

import numpy as np
import pandas as pd
import requests

API = "https://api.energidataservice.dk/dataset"
LAGS = 12


def eds(dataset, **params):
    for _ in range(4):
        r = requests.get(f"{API}/{dataset}", params={"limit": 0, **params}, timeout=600)
        if r.status_code == 429:  # rate limit, they ask for 5 min
            time.sleep(310)
            continue
        r.raise_for_status()
        return pd.DataFrame(r.json()["records"])
    raise RuntimeError(f"{dataset}: still rate limited")


def nw_test(x, lags=LAGS):
    """mean of x = 0: t with newey-west (bartlett) standard error, normal p, two-sided"""
    x = np.asarray(x, float)
    n, e = len(x), x - x.mean()
    var = e @ e / n
    for lag in range(1, lags + 1):
        var += 2 * (1 - lag / (lags + 1)) * (e[lag:] @ e[:-lag]) / n
    t = x.mean() / math.sqrt(var / n)
    return {"n": n, "mean": x.mean(), "se": math.sqrt(var / n), "t": t, "p": math.erfc(abs(t) / math.sqrt(2))}


# hourly data, same sources as datamap.py
old = eds("CapacityauctionDK1", start="1999-07-01", end="2022-01-01")
new = eds("CapacityAuction", start="2022-01-01", end="2022-10-01", filter='{"PriceArea":["DK1"]}')
auction = pd.concat([old, new])
prices = eds("Elspotprices", start="1999-07-01", end="2022-10-01", filter='{"PriceArea":["DK1","DE"]}',
             columns="HourUTC,HourDK,PriceArea,SpotPriceEUR")
px = prices.pivot_table(index="HourUTC", columns="PriceArea", values="SpotPriceEUR")

h = auction.merge(px, left_on="HourUTC", right_index=True, how="left")
h["month"] = pd.to_datetime(h["HourDK"]).dt.to_period("M")
h["to_de"] = h["SoldExportCapacity"].abs()
h["to_dk1"] = h["SoldImportCapacity"].abs()
h["up_de"] = (h["DE"] - h["DK1"]).clip(lower=0)    # what 1 MW to DE earns this hour
h["up_dk1"] = (h["DK1"] - h["DE"]).clip(lower=0)  # what 1 MW to DK1 earns this hour
h["income"] = h["MonthlyAuctionConRentEUR"].fillna(0) + h["YearlyAuctionConRentEUR"].fillna(0)
h["payout"] = h["to_de"] * h["up_de"] + h["to_dk1"] * h["up_dk1"]

# per MW-hour payout of each direction, every month with prices (for the guess)
pm = pd.DataFrame({"month": pd.to_datetime(prices["HourDK"]).dt.to_period("M"), "HourUTC": prices["HourUTC"]})
pm = pm.drop_duplicates("HourUTC").merge(px, left_on="HourUTC", right_index=True)
pm["up_de"] = (pm["DE"] - pm["DK1"]).clip(lower=0)
pm["up_dk1"] = (pm["DK1"] - pm["DE"]).clip(lower=0)
per_mw = pm.dropna(subset=["DE", "DK1"]).groupby("month")[["up_de", "up_dk1"]].mean()

g = h.groupby("month")
m = pd.DataFrame({"income": g["income"].sum(), "payout": g["payout"].sum(),
                  "to_de_mwh": g["to_de"].sum(), "to_dk1_mwh": g["to_dk1"].sum()})
m["right_mwh"] = m["to_de_mwh"] + m["to_dk1_mwh"]

usable = pd.read_csv("results/datamap.csv")
usable = usable[usable["usable"]]
m = m[m.index.astype(str).isin(usable["month"])].copy()
only_dk1 = set(usable.loc[usable["only_to_dk1"], "month"])

m["price"] = m["income"] / m["right_mwh"]      # € per MWh of rights
m["paid"] = m["payout"] / m["right_mwh"]
m["gap"] = m["paid"] - m["price"]
m["period"] = pd.cut(m.index.year, [2006, 2010, 2014, 2018, 2022], labels=["2007-2010", "2011-2014", "2015-2018", "2019-2022"])


def guess(month, col):
    years = [2, 3, 4] if month.month == 12 else [1, 2, 3]
    past = [pd.Period(year=month.year - k, month=month.month, freq="M") for k in years]
    vals = [per_mw.at[p, col] if p in per_mw.index else np.nan for p in past]
    return np.mean(vals) if not np.isnan(vals).any() else np.nan


m["guess"] = [(guess(t, "up_de") * r.to_de_mwh + guess(t, "up_dk1") * r.to_dk1_mwh) / r.right_mwh
              for t, r in m.iterrows()]
m["err_auction"] = (m["price"] - m["paid"]).abs()
m["err_guess"] = (m["guess"] - m["paid"]).abs()

t1 = nw_test(m["gap"])
t1.update({"median": m["gap"].median(), "share_paid_more": (m["payout"] > m["income"]).mean(),
           "income_over_payout": m["income"].sum() / m["payout"].sum(),
           "first": str(m.index.min()), "last": str(m.index.max())})
by_period = {str(k): {"n": len(v), "mean_gap": v["gap"].mean(), "income_over_payout": v["income"].sum() / v["payout"].sum()}
             for k, v in m.groupby("period", observed=True)}
dk1 = m[m.index.astype(str).isin(only_dk1)]
t_dk1 = nw_test(dk1["gap"]) | {"note": "fewer than 60 months, no conclusion (RULES.md)"}
both = m.dropna(subset=["guess"])
t2 = nw_test(both["err_auction"] - both["err_guess"]) | {
    "mae_auction": both["err_auction"].mean(), "mae_guess": both["err_guess"].mean()}

out = {"test1_gap": t1, "by_period": by_period, "germany_to_dk1_only": t_dk1, "test2_guess_vs_auction": t2}
m.round(4).reset_index().to_csv("results/monthly.csv", index=False)
with open("results/tests.json", "w") as f:
    json.dump(out, f, indent=2, default=float)
print(json.dumps(out, indent=2, default=lambda v: round(float(v), 4)))
