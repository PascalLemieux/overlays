# Post 3 draft

Coins or perps? The cost of financing crypto exposure is not a constant.

Two ways to hold exposure E in an account of value V:
A. Buy E of coins. The rest of the cash earns the bill yield y.
B. Hold E of perps. Pay funding f on E. Everything except a margin buffer H earns y.

B minus A = E (y - f) - H y

So the choice is the spread between the bill yield and funding, and the size of the margin buffer.

The spread, Bitcoin perp on Binance and 13-week US Treasury bills, January 2020 to May 2026:
- Funding averaged 12.0% a year; bills 2.9%.
- The perp cost 9.2% a year more on average, and was cheaper on only 28% of days.
- After a 30-day rally of 10%+: 20.8% a year dearer. After a 10%+ fall: 0.4%.

Funding is the market's price of leverage. It is high when longs crowd in and drops to the bill yield after a sell-off. A rolling CPPI holds most exposure after rallies, so it pays the dear rate: 12.5% a year per unit of exposure.

The buffer is the worst loss before collateral can be topped up:
- Top-up within 1 minute: 7% of notional for a plain long perp
- Within 1 hour: 24%
- Within 1 day: 52%

The worst windows start between 12 and 13 March 2020. Crashes unfold over minutes, so fast collateral removes most of the buffer. A CPPI sells as it falls: its buffer is 9% at an hour, 20% at a day.

In practice:
1. Perps vs coins is a state-dependent decision. The spread is a signal, not a constant.
2. Collateral that moves within a minute instead of a day is worth 130 bp a year on a long perp at the sample's average bill yield.
3. The overlay's floor caps its own margin need.

On the economics of perpetual futures and their funding: He, Manela, Ross and von Wachter (2022).
https://arxiv.org/abs/2212.06888

Notebook and code: https://github.com/PascalLemieux/overlays

Next: two clocks, a fast one for the multiplier and a slow one for the window.

#quant #crypto #perpetualfutures #riskmanagement

---

Images to attach, in order: figures/03_margin_latency.png (hero), figures/03_carry_spread.png. Equation image figures/03_eq_routes.png if a carousel is used.
