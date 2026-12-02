# Post 5 draft

Protecting a basket: one overlay on the basket, or one on each coin?

Ten Binance perps, chosen by rule: the most traded in the year to May 2026 among those listed by 2020. ETH, BTC, SOL, XRP, DOGE, BNB, ZEC, ADA, LINK, AVAX. Equal weights, 1 October 2020 to May 2026, net of fees, slippage and funding.

Two constructions:
1. One rolling CPPI on the 1/N basket.
2. Ten CPPI coins, one overlay per coin, held 1/N, no capital moved between them.

The second keeps the floor whatever the correlations. Each sleeve holds 90% of its own rolling high, a sum of maxima is at least the maximum of the sum, so the basket holds 90% of its own. In the data: never below 90.07%.

But a CPPI coin is not a less correlated coin. Average hourly correlation on the most volatile days: 0.68 for the coins, 0.67 for the CPPI coins. Each overlay cuts its coin when it falls, and they fall together.

Head to head, a year:
- 1/N basket: 65.4%, Sharpe 1.06, max drawdown 78%
- Basket at 61% target, rest in cash: 45.9%, Sharpe 1.07, max drawdown 56%
- CPPI on the basket: 22.1%, Sharpe 0.66, max drawdown 63%
- Basket of CPPI coins: 11.0%, Sharpe 0.46, max drawdown 71%

The CPPI coins traded 13 times their value a year. One coin's noise is larger than the basket's, and ten overlays chase it.

In practice:
1. Diversify first, protect second.
2. A weight on a CPPI coin is a dynamic weight on the coin. Here that rule lost.
3. On one coin or ten, the overlay as specified so far loses to holding the same assets at the same exposure.

The survivors caveat applies: delisted coins are not in the universe, which flatters the raw basket most.

Rebalancing within a no-trade region across several assets: Leland (1999).
https://escholarship.org/uc/item/0fw6k0hm

Notebook and code: https://github.com/PascalLemieux/overlays

Next: regime features, and which ones carry information for running the overlay.

#quant #portfolioinsurance #crypto #riskmanagement

---

Images to attach, in order: figures/05_head_to_head.png (hero), figures/05_cppi_coins.png. Equation images in figures/05_eq_*.png if a carousel is used.
