# Text of notebook 2

The sentences of `02_costs_and_protection.ipynb` that quote results. The notebook fills in every `{...}` from
its own tables when it runs and shows each block under the cell that computed the numbers. Edit the wording
here, never the numbers. A block starts at a `## key` line.

## claim

- **A band set from costs cuts the trading bill from {trading[Five-point band]:.1f}% to {trading[CPPI]:.1f}% a year.** The Whalley-Wilmott band, taken over from option hedging, puts the half-width at {h50:.0f} points of exposure around a 50% target, not 5. The overlay then trades {turnover_new:.1f} times its value a year instead of {turnover_old:.0f}, and returns {ret[CPPI]:.1f}% a year net of all costs instead of {ret[Five-point band]:.1f}%.
- **But it does no better than holding less.** A constant {xbar:.0f}% in the perp, the overlay's average exposure, returned {ret[Mix]:.1f}% a year with a Sharpe ratio of {sharpe[Mix]:.2f} and a maximum drawdown of {mdd[Mix]:.0f}%. The overlay: {ret[CPPI]:.1f}%, {sharpe[CPPI]:.2f} and {mdd[CPPI]:.0f}%.
- **What it protects is the crash.** On {crash_day:%-d %B %Y} the perp lost {crash[Hold]:.0f}% in a day, the constant mix {crash[Mix]:.0f}% and the overlay {crash[CPPI]:.0f}%. On the ten worst days of the perp, the overlay lost {worst10[CPPI]:.1f}% on average and the constant mix {worst10[Mix]:.1f}%. In {bear_year}, a slow fall, both lost {bear[CPPI]:.0f}%.

## band

With a cost of {cost_bp:.0f} basis points a trade and a relative risk aversion of {a:g}, the half-width of the band is:

- **{h100:.0f} points** at a target of 100%, a new high of the window, where only the lower side counts;
- **{h50:.0f} points** at a target of 50%;
- **{h10:.0f} points** at a target of 10%, close to the floor.

A constant mix with the same cost and risk aversion would hold {xbar:.0f}% within {mix_h:.1f} points. At the same exposure the overlay's band is {ratio:.0f} times wider, because its target moves {m_less:.0f} times as fast as the value of the account and following it costs as much more. A risk aversion of 10 instead of 1 would narrow every band by a factor of {narrow:.1f}.

## sweep

Each point is one run of the overlay over the whole history, from a risk aversion of {a_max:g} on the left to {a_min:g} on the right. It is shown to check the trade-off, not to choose the width.

- **Costs.** Fees and slippage fall from {sweep_cost_first:.1f}% a year at the narrowest band to {sweep_cost_theory:.2f}% at the theoretical one.
- **Tracking error.** The distance from the ideal overlay, rebalanced every minute at no cost, rises from {sweep_te_first:.1f}% a year to {sweep_te_theory:.0f}%.
- **The trade-off.** The cost plus half the variance of the tracking error, the quantity the band is built to minimise, is lowest at {h_best:.0f} points in the sweep. Theory says {h50:.0f}: the same order, with no fitting.

There is more than costs in the gap. From the narrowest band to the theoretical one the net return rises from {sweep_ret_first:.1f}% to {sweep_ret_theory:.1f}% a year, more than the {saved:.1f} points of fees and slippage saved and the {funding_saved:.1f} points of funding saved on a lower exposure. The rest comes from the market: one hour of the Bitcoin perp varies {vr:.0f}% less than sixty independent minutes would. Prices partly reverse within the hour, and a rule that buys after every rise and sells after every fall pays for each reversal. The band stops it from chasing them.

## benchmark

The overlay with the band of section 1 against the two benchmarks, over the same {years:.1f} years:

- **Against the perp.** The overlay cuts the maximum drawdown from {mdd[Hold]:.0f}% to {mdd[CPPI]:.0f}% and the worst days from {es[Hold]:.1f}% to {es[CPPI]:.1f}%, at the price of {ret_gap_hold:.0f} points of return a year and a lower Sharpe ratio, {sharpe[CPPI]:.2f} against {sharpe[Hold]:.2f}.
- **The floor.** The wider band gives up a little of the guarantee: {breaches[CPPI]:.0f} episodes below the floor, the worst {worst_breach[CPPI]:.2f}% of the floor, against {breaches[Five-point band]:.0f} and {worst_breach[Five-point band]:.2f}% with the five-point band. The worst came on {breach_day:%-d %B %Y}, a fall of {breach_move:.1f}% in one minute with the exposure {breach_gap:.0f} points above its target.
- **Against the fair benchmark.** A constant {xbar:.0f}% in the perp does all of that and better: {ret[Mix]:.1f}% a year, a Sharpe ratio of {sharpe[Mix]:.2f}, a maximum drawdown of {mdd[Mix]:.0f}%, {es[Mix]:.1f}% on the worst days. It pays the same funding, {funding[Mix]:.1f}% a year against {funding[CPPI]:.1f}%, and almost nothing in trading.

The risk the overlay removes from the perp is removed by holding less of it. What the overlay adds on top costs {ret_gap_mix:.1f} points of return a year.

## years

Year by year, the overlay's worst drawdown is smaller than the perp's in every year, and close to the constant mix's: it is the lower exposure doing the work.

- **The crash.** On {crash_day:%-d %B %Y} the perp lost {crash[Hold]:.0f}% in a day. The constant mix lost {crash[Mix]:.0f}%, the overlay {crash[CPPI]:.0f}%: it cut its exposure within minutes of the first fall. This is what the overlay is for.
- **The ordinary bad days.** On the ten worst days of the perp, the overlay lost {worst10[CPPI]:.1f}% on average and the constant mix {worst10[Mix]:.1f}%. On {whipsaw_day:%-d %B %Y} the overlay lost {whipsaw[CPPI]:.1f}%, more than the perp's {whipsaw[Hold]:.1f}%: it sold out near the low of the crash, bought back after the rebound and fell with the market again.
- **The choppy year.** In {chop_year} the perp gained {chop[Hold]:.0f}% and the constant mix {chop[Mix]:.0f}%. The overlay lost {chop_loss:.0f}%: every fall cut its exposure and every recovery bought it back higher.
- **The slow fall.** In {bear_year} the perp lost {bear[Hold]:.0f}%, the overlay {bear[CPPI]:.0f}% and the constant mix {bear[Mix]:.0f}%. A six-hour floor follows a year-long decline down.
- **The rallies.** In {bull_year} the perp gained {bull[Hold]:.0f}%, the overlay {bull[CPPI]:.0f}% and the constant mix {bull[Mix]:.0f}%.

## takeaways

1. The width of the band follows from the cost and the multiplier: the cube root of the cost, the multiplier minus one to the power two thirds. Volatility drops out.
2. Set that way, it is {h50:.0f} points around a 50% target, and the overlay trades {turnover_new:.1f} times its value a year instead of {turnover_old:.0f}. Fees and slippage fall from {trading[Five-point band]:.1f}% to {trading[CPPI]:.1f}% a year.
3. The wide band also stops the overlay from chasing moves that reverse within the hour. Net return: {ret[CPPI]:.1f}% a year instead of {ret[Five-point band]:.1f}%.
4. Against the perp the overlay reduces risk. Against a constant {xbar:.0f}%, the fair benchmark, it does not: {ret[Mix]:.1f}% a year and a Sharpe ratio of {sharpe[Mix]:.2f} for the mix, {ret[CPPI]:.1f}% and {sharpe[CPPI]:.2f} for the overlay.
5. It earns its keep on a crash day, {crash_day:%-d %B %Y}: {crash[CPPI]:.0f}% lost against {crash[Mix]:.0f}% for the mix. Not on ordinary bad days, and not in a slow bear market.

## practical

1. **Setting the band.** Take the cost rate, the multiplier and a stated risk aversion, and the band follows: about {h50:.0f} points around a 50% target at 6 basis points and a risk aversion of 1. No backtest is needed to choose it, and a five-point band is too narrow by a factor of {factor:.0f}.
2. **What the product does.** A rolling CPPI is insurance against a crash within the window: on the worst day of the sample it lost {crash[CPPI]:.0f}% where a static holding with the same average exposure lost {crash[Mix]:.0f}%.
3. **What it costs.** {ret_gap_mix:.1f} points of return a year against that static holding, over a sample with one crash of that size. An investor who wants lower drawdowns, and not specifically a bound on intraday losses, gets them more cheaply by holding less.

## post

# Post 2 draft

A rolling CPPI on Bitcoin, part 2: what it costs and what it protects.

Post 1 ran the overlay with a 5-point rebalancing band. It traded {turnover_old:.0f} times its value a year and lost {trading[Five-point band]:.1f}% a year to fees and slippage.

The band can be derived instead of chosen. Whalley and Wilmott (1997) give the optimal no-trade band for hedging under proportional costs: the cube root of the cost times the hedge's gamma squared, over risk aversion. For a CPPI with multiplier m, the gap between target and position opens at (m - 1) times the exposure. Volatility drops out.

At 6 bp a trade and a risk aversion of 1:
- {h50:.0f} points around a 50% target, not 5
- {turnover_new:.1f} times its value traded a year
- fees and slippage {trading[CPPI]:.1f}% a year

Net return rose from {ret[Five-point band]:.1f}% to {ret[CPPI]:.1f}% a year. Not only from costs: an hour of Bitcoin varies {vr:.0f}% less than sixty minutes would, and a tight band chases moves that reverse.

The fair benchmark: a constant {xbar:.0f}% in the perp, the overlay's average exposure, same band rule, same costs. {start} to {end}, funding paid:
- CPPI: {ret[CPPI]:.1f}% a year, Sharpe {sharpe[CPPI]:.2f}, max drawdown {mdd[CPPI]:.0f}%
- Constant mix: {ret[Mix]:.1f}% a year, Sharpe {sharpe[Mix]:.2f}, max drawdown {mdd[Mix]:.0f}%
- Holding the perp: {ret[Hold]:.1f}% a year, Sharpe {sharpe[Hold]:.2f}, max drawdown {mdd[Hold]:.0f}%

The drawdown the overlay saves against the perp is saved by holding less.

What it protects:
- {crash_day:%-d %B %Y}, lost in a day: perp {crash[Hold]:.0f}%, mix {crash[Mix]:.0f}%, CPPI {crash[CPPI]:.0f}%. The brake worked.
- Ten worst days of the perp, average loss: CPPI {worst10[CPPI]:.1f}%, mix {worst10[Mix]:.1f}%.
- {bear_year}, a slow fall: both lost {bear[CPPI]:.0f}%.

In practice:
1. Set the band from costs and the multiplier, not by default. Five points is too narrow by a factor of {factor:.0f}.
2. A rolling CPPI is crash insurance within the window. Here it cost {ret_gap_mix:.1f} points a year against holding less, for one crash in {years:.0f} years.

The CPPI itself: Black and Perold (1992). The band: Whalley and Wilmott (1997).
https://doi.org/10.1111/1467-9965.00034

Notebook and code: https://github.com/PascalLemieux/overlays

Next: financing the exposure, coins or perps.

#quant #portfolioinsurance #crypto #riskmanagement

---

Images to attach, in order: figures/02_band_tradeoff.png (hero), figures/02_years.png. Equation images in figures/02_eq_*.png if a carousel is used.
