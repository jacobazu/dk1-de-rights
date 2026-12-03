# DK1-Germany transmission rights (WIP)

A right to send power from DK1 to Germany pays the price difference whenever Germany is dearer, and nothing otherwise.
So a monthly right is a strip of options on the price spread. Were these rights sold for less than they paid out?

Kept simple on purpose: payout is the hourly spread the right would have earned, price is what the auction took in.

![Auction price and payout per month](results/price_vs_payout.png)

## Results, Jan 2007 to Sep 2022 (182 months)

Tests in [RULES.md](RULES.md). Numbers in [results/tests.json](results/tests.json).

| | |
|---|---|
| Auction price, average | 2.54 € per MWh of rights |
| Paid out, average | 2.95 € per MWh of rights |
| Gap (paid out − price) | +0.41, Newey-West p = 0.10: not significant |
| Months where rights paid out more | 51% |
| Auction price against a 3-year same-month guess, mean error | 1.54 vs 1.98 €/MWh, p = 0.02 |

- Over the whole period the auctions took in 83% of what the rights paid out, but month by month the gap is about
  zero (median 0.01 €/MWh). So no clear discount.
- The auction priced the rights better than a simple guess from the same month in earlier years.
- Germany to DK1 alone: only 46 months, too few to conclude anything.

## Limits

- Energinet's data gives the auction income for both directions together, so the test is on both together.
- Before 2007 no auction income is recorded. After Sep 2022 the results are at JAO and are not included.
- Before market coupling, holders had to send power to earn the spread, so the payout here is the most a right
  could earn in those years.

## Data

- Auction results and day-ahead prices: [Energi Data Service](https://www.energidataservice.dk), source: Energinet,
  [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
- Later auctions: [JAO](https://www.jao.eu). Not stored or shown here.

## License

Code: [MIT](LICENSE). Not trading advice.
