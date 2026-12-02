# Post 1 draft

Does a rolling CPPI make Bitcoin a better risk-adjusted holding? Not as usually specified.

A CPPI keeps the account above a floor by holding a multiple of the cushion in the risky asset. Anchor the floor on the all-time high and the first 10% fall locks the account in cash for good. On the Bitcoin perp, from 8 March 2020.

A rolling CPPI anchors the floor on the high of a recent window instead:

- floor = 90% of the highest value of the last 6 hours
- exposure = 10 x (value - floor), at most 100%

At a new high the account is fully invested. It trades only when exposure leaves a band of 5 points around the target. Binance USDT-margined perp, 1-minute bars, January 2020 to May 2026, 6 bp a trade and the funding actually paid.

What it delivers:
- The floor held. 2 breaches in 6.4 years, the worst 0.18% of the floor.
- No cash-lock. Longest spell below 10% exposure: 3.1 hours.

What it costs:
- 151 times its value traded a year, 57 trades a day.
- Fees and slippage: 9.1% a year. Funding: 10.8% a year.

The result, net of all of it:
- Rolling CPPI: 0.3% a year, Sharpe 0.27, max drawdown 86%.
- Holding the perp: 27.2% a year, Sharpe 0.71, max drawdown 80%.

Why: the guarantee is written over six hours. A loss is bounded at about 10% per window, and nothing bounds the next one. From February 2021 to November 2022 Bitcoin fell slowly enough for the floor to follow it down.

In practice:
1. A rolling CPPI is an intraday crash brake that re-engages on its own. It is not drawdown control.
2. With a fixed 5-point band, trading costs swallow what the brake saves.
3. Band width and window length have to come from the market. Posts 2 and 4.

The rolling floor is the drawdown constraint of Grossman and Zhou (1993) and the TIPP of Estep and Kritzman (1988), with a memory.
https://doi.org/10.1111/j.1467-9965.1993.tb00044.x

Notebook and code: https://github.com/PascalLemieux/overlays

Next: what it costs and what it protects.

#quant #portfolioinsurance #crypto #riskmanagement

---

Images to attach, in order: figures/01_equity_exposure.png (hero). Equation images in figures/01_eq_*.png if a carousel is used.
