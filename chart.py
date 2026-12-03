"""Chart of auction price and payout per month, from results/monthly.csv. Writes results/price_vs_payout.png."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

m = pd.read_csv("results/monthly.csv")
m["date"] = pd.PeriodIndex(m["month"], freq="M").to_timestamp()
roll = m.set_index("date")[["price", "paid"]].rolling(12, min_periods=6).mean()  # 12 usable months

fig, ax = plt.subplots(figsize=(9, 4))
ax.scatter(m["date"], m["paid"], s=8, color="#d95f02", alpha=0.35, label="Paid out, each month")
ax.plot(roll.index, roll["paid"], color="#d95f02", lw=2, label="Paid out, 12-month average")
ax.plot(roll.index, roll["price"], color="#1b9e77", lw=2, label="Auction price, 12-month average")
ax.set_ylabel("€ per MWh of rights")
ax.set_ylim(0, min(20, m["paid"].max() * 1.05))
ax.legend(frameon=False, fontsize=9)
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
fig.savefig("results/price_vs_payout.png", dpi=150)
