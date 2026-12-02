# Post 2 draft

A rolling CPPI on Bitcoin, part 2: what it costs and what it protects.

Post 1 ran the overlay with a 5-point rebalancing band. It traded 151 times its value a year and lost 9.1% a year to fees and slippage.

The band can be derived instead of chosen. Whalley and Wilmott (1997) give the optimal no-trade band for hedging under proportional costs: the cube root of the cost times the hedge's gamma squared, over risk aversion. For a CPPI with multiplier m, the gap between target and position opens at (m - 1) times the exposure. Volatility drops out.

At 6 bp a trade and a risk aversion of 1:
- 26 points around a 50% target, not 5
- 3.3 times its value traded a year
- fees and slippage 0.2% a year

Net return rose from 0.3% to 14.5% a year. Not only from costs: an hour of Bitcoin varies 13% less than sixty minutes would, and a tight band chases moves that reverse.

The fair benchmark: a constant 63% in the perp, the overlay's average exposure, same band rule, same costs. January 2020 to May 2026, funding paid:
- CPPI: 14.5% a year, Sharpe 0.55, max drawdown 67%
- Constant mix: 22.1% a year, Sharpe 0.71, max drawdown 60%
- Holding the perp: 27.2% a year, Sharpe 0.71, max drawdown 80%

The drawdown the overlay saves against the perp is saved by holding less.

What it protects:
- 12 March 2020, lost in a day: perp 40%, mix 26%, CPPI 20%. The brake worked.
- Ten worst days of the perp, average loss: CPPI 10.0%, mix 10.0%.
- 2022, a slow fall: both lost 47%.

In practice:
1. Set the band from costs and the multiplier, not by default. Five points is too narrow by a factor of 5.
2. A rolling CPPI is crash insurance within the window. Here it cost 7.5 points a year against holding less, for one crash in 6 years.

The CPPI itself: Black and Perold (1992). The band: Whalley and Wilmott (1997).
https://doi.org/10.1111/1467-9965.00034

Notebook and code: https://github.com/PascalLemieux/overlays

Next: financing the exposure, coins or perps.

#quant #portfolioinsurance #crypto #riskmanagement

---

Images to attach, in order: figures/02_band_tradeoff.png (hero), figures/02_years.png. Equation images in figures/02_eq_*.png if a carousel is used.
