# Text of notebook 5

The sentences of `05_basket.ipynb` that quote results. The notebook fills in every `{...}` from
its own tables when it runs and shows each block under the cell that computed the numbers. Edit the wording
here, never the numbers. A block starts at a `## key` line.

## claim

- **Protect the basket, not the coins.** On ten Binance perps from {start} to {end}, net of costs, one CPPI on the 1/N basket returned {ret[CPPI on the basket]:.1f}% a year with a Sharpe ratio of {sharpe[CPPI on the basket]:.2f}. A basket of ten CPPI coins returned {ret[CPPI coins]:.1f}% with {sharpe[CPPI coins]:.2f}, and drew down more: {mdd[CPPI coins]:.0f}% against {mdd[CPPI on the basket]:.0f}%.
- **The basket of CPPI coins keeps its floor whatever the correlations.** At worst it stood at {portfolio_floor:.2f}% of its own six-hour high, as the algebra says it must. But each coin trades its own noise: {turnover[CPPI coins]:.0f} times the account a year, against {turnover[CPPI on the basket]:.0f}.
- **Neither beats holding less.** The 1/N basket with a target of {xbar:.0f}% invested and the rest in cash returned {ret[Basket and cash]:.1f}% a year, with a Sharpe ratio of {sharpe[Basket and cash]:.2f} and a maximum drawdown of {mdd[Basket and cash]:.0f}%.

## coins

What turning a coin into a CPPI coin changes, over {years:.1f} years:

- **The tails shrink on both sides.** Bitcoin's worst day was {btc_worst_raw:.1f}% and its CPPI coin's {btc_worst_cppi:.1f}%. Its best day was {btc_best_raw:.1f}% and the CPPI coin's {btc_best_cppi:.1f}%. At the 1st and 99th percentiles of days: {btc_q01_raw:.1f}% and {btc_q99_raw:.1f}% for Bitcoin, {btc_q01_cppi:.1f}% and {btc_q99_cppi:.1f}% for the CPPI coin. Most of the cut is on the right: the overlay gives up more of the best days than it saves on the worst.
- **The correlations do not change.** Hour by hour, the ten coins have an average pairwise correlation of {corr_raw_calm:.2f} on calm days and {corr_raw_stress:.2f} on the {stress_n} most volatile days. The ten CPPI coins: {corr_cppi_calm:.2f} and {corr_cppi_stress:.2f}. Each overlay cuts its coin when it falls, and the coins fall together.
- **The exposures move together, a little.** The daily exposures of the ten CPPI coins have an average pairwise correlation of {exposure_corr:.2f}. On the most volatile days they held {exp_stress:.0f}% of their value in their coins on average, against {exp_calm:.0f}% on the others: a six-hour floor cuts and restores within the day.

A basket of CPPI coins is not a more diversified basket. It is the same basket, with each coin's position cut and restored on its own clock.

## head

Over {years:.1f} years from {start}, the first day all ten coins trade:

- **The raw basket** returned {ret[Basket]:.1f}% a year, with a maximum drawdown of {mdd[Basket]:.0f}%: a sample dominated by the rally of {big_year}, when it gained {big_gain:.0f}%.
- **Holding less** of it, a target of {xbar:.0f}% invested ({expo[Basket and cash]:.0f}% on average after drift within the bands), kept the Sharpe ratio, {sharpe[Basket and cash]:.2f} against {sharpe[Basket]:.2f}, and cut the drawdown to {mdd[Basket and cash]:.0f}%.
- **One CPPI on the basket**, at about the same average exposure, {expo[CPPI on the basket]:.0f}%, returned {ret[CPPI on the basket]:.1f}% a year, with a Sharpe ratio of {sharpe[CPPI on the basket]:.2f} and a maximum drawdown of {mdd[CPPI on the basket]:.0f}%.
- **The basket of CPPI coins** returned {ret[CPPI coins]:.1f}% a year, with a Sharpe ratio of {sharpe[CPPI coins]:.2f} and a maximum drawdown of {mdd[CPPI coins]:.0f}%. It traded {turnover[CPPI coins]:.0f} times its value a year, against {turnover[CPPI on the basket]:.0f} for the CPPI on the basket and {turnover[Basket and cash]:.1f} for the basket and cash.

Diversifying first and protecting second is better than the other way round: the basket's own moves are smoother than any coin's, so one overlay on it is whipsawed less than ten overlays on the coins. Both lose to the basket held at the same exposure without an overlay, as the single coin did in posts 2 and 4.

## takeaways

1. A basket of CPPI coins holds at least 90% of its own rolling high whatever the correlations, as long as no capital moves between sleeves. In the data it never went below {portfolio_floor:.2f}%.
2. CPPI coins are as correlated as the coins, {corr_cppi_stress:.2f} against {corr_raw_stress:.2f} on the most volatile days. The overlay cuts exposure; it does not diversify.
3. One CPPI on the basket beats ten CPPIs on the coins: {ret[CPPI on the basket]:.1f}% a year against {ret[CPPI coins]:.1f}%, a Sharpe ratio of {sharpe[CPPI on the basket]:.2f} against {sharpe[CPPI coins]:.2f}, with half the trading.
4. Both lose to holding the basket at the same exposure: {ret[Basket and cash]:.1f}% a year, a Sharpe ratio of {sharpe[Basket and cash]:.2f}.

## practical

1. **Diversify before the overlay.** One floor on the basket costs less and earns more than a floor on every coin. The per-coin construction buys an exact portfolio floor, and pays for it in turnover.
2. **Weights on CPPI coins are a dynamic allocation.** A weight on a CPPI coin is a weight on the coin times its exposure, so a basket of CPPI coins is a rule that trades each coin on its own trend. On these ten coins, over this period, that rule lost.
3. **The benchmark stays the same.** On one coin or ten, the rolling CPPI as specified so far does not beat the same assets held at the same average exposure.

## post

# Post 5 draft

Protecting a basket: one overlay on the basket, or one on each coin?

Ten Binance perps, chosen by rule: the most traded in the year to May 2026 among those listed by 2020. {coins}. Equal weights, {start} to {end}, net of fees, slippage and funding.

Two constructions:
1. One rolling CPPI on the 1/N basket.
2. Ten CPPI coins, one overlay per coin, held 1/N, no capital moved between them.

The second keeps the floor whatever the correlations. Each sleeve holds 90% of its own rolling high, a sum of maxima is at least the maximum of the sum, so the basket holds 90% of its own. In the data: never below {portfolio_floor:.2f}%.

But a CPPI coin is not a less correlated coin. Average hourly correlation on the most volatile days: {corr_raw_stress:.2f} for the coins, {corr_cppi_stress:.2f} for the CPPI coins. Each overlay cuts its coin when it falls, and they fall together.

Head to head, a year:
- 1/N basket: {ret[Basket]:.1f}%, Sharpe {sharpe[Basket]:.2f}, max drawdown {mdd[Basket]:.0f}%
- Basket at {xbar:.0f}% target, rest in cash: {ret[Basket and cash]:.1f}%, Sharpe {sharpe[Basket and cash]:.2f}, max drawdown {mdd[Basket and cash]:.0f}%
- CPPI on the basket: {ret[CPPI on the basket]:.1f}%, Sharpe {sharpe[CPPI on the basket]:.2f}, max drawdown {mdd[CPPI on the basket]:.0f}%
- Basket of CPPI coins: {ret[CPPI coins]:.1f}%, Sharpe {sharpe[CPPI coins]:.2f}, max drawdown {mdd[CPPI coins]:.0f}%

The CPPI coins traded {turnover[CPPI coins]:.0f} times their value a year. One coin's noise is larger than the basket's, and ten overlays chase it.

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
