# Rules

Changes go in a new dated section below; this one is not edited.

## 4 Dec 2026

### Data

- Auction data: Energi Data Service `CapacityauctionDK1` (to Dec 2021) and `CapacityAuction`, price area DK1
  (Jan to Sep 2022). Day-ahead prices: `Elspotprices`, DK1 and DE, hourly, joined on `HourUTC`. Months by Danish time.
- A month is used if MW were sold in either direction, both price series are complete, and the auction income is
  above 0 (`usable` in `results/datamap.csv`): 182 months, Jan 2007 to Sep 2022.
- To DE = DK1 to Germany (`SoldExportCapacity`, sign dropped). To DK1 = Germany to DK1 (`SoldImportCapacity`).

### Measures, per month t

- Income I_t (€) = sum over hours of `MonthlyAuctionConRentEUR` + `YearlyAuctionConRentEUR`: what the rights for that
  month were sold for.
- Payout P_t (€) = sum over hours of [to DE MW × max(DE − DK1, 0) + to DK1 MW × max(DK1 − DE, 0)].
- Right-hours H_t (MWh) = sum over hours of (to DE MW + to DK1 MW).
- Gap G_t = (P_t − I_t) / H_t, in € per MWh of rights. Above 0: the rights paid out more than they were sold for.

### Test 1 (main): were the rights sold for less than they paid out?

- H0: mean of G_t = 0. Two-sided, 5%. t-statistic with Newey-West standard errors, 12 lags (yearly rights tie
  12 months together).
- Also shown: median G_t, share of months with P_t > I_t, and sum of I_t / sum of P_t.
- Shown by period, no tests: 2007-2010, 2011-2014, 2015-2018, 2019-Sep 2022.

### Germany to DK1 alone (shown, not concluded)

- Months where only Germany to DK1 was sold (46): the same gap for that direction alone. Fewer than 60 months, so
  no conclusion is drawn from it, whatever the p-value.

### Test 2: does a simple guess price the rights as well as the auction?

- Guess for month t of year Y, per direction: the average over 3 years of the payout per MW-hour,
  sum of max(spread, 0) / hours, in the same calendar month. Years Y-1, Y-2, Y-3; for December Y-2, Y-3, Y-4, so
  only months that ended before 1 December of Y-1 are used (the yearly auction is held in December).
- Guess B_t = (guess to DE × to DE MWh + guess to DK1 × to DK1 MWh) / H_t.
- Errors: auction |I_t / H_t − P_t / H_t|, guess |B_t − P_t / H_t|.
- H0: mean of (auction error − guess error) = 0. Diebold-Mariano, Newey-West, 12 lags, two-sided, 5%.

### What it would mean

- Test 1 not significant: the rights were sold for about what they paid out, on average. That is a result too.
- Before market coupling, holders had to send power to earn the spread, so max(spread, 0) is the most a right could
  earn then; the 2007-2010 period is read with that in mind.
- The years after Sep 2022 (JAO) are not included.
