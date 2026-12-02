# Text of notebook 1

The sentences of `01_rolling_cppi.ipynb` that quote results. The notebook fills in every `{...}` from
its own tables when it runs and shows each block under the cell that computed the numbers. Edit the wording
here, never the numbers. A block starts at a `## key` line.

## claim

- **Not in the base case.** Net of fees, slippage and funding, a rolling CPPI on the Bitcoin perp, with a floor at 90% of the highest value of the last six hours and a multiplier of 10, returned {ret[CPPI]:.1f}% a year from {start} to {end}, with a Sharpe ratio of {sharpe[CPPI]:.2f} and a maximum drawdown of {mdd[CPPI]:.0f}%. Holding the perp returned {ret[Hold]:.1f}% a year, with a Sharpe ratio of {sharpe[Hold]:.2f} and a maximum drawdown of {mdd[Hold]:.0f}%.
- **The floor holds, minute by minute.** The account closed a minute below its floor {breaches} times in {years:.1f} years, by {worst_breach:.2f}% of the floor at worst. And it never gets cash-locked: the longest spell below 10% exposure lasted {longest_out:.1f} hours. The same overlay anchored on the all-time high has been in cash since {locked:%-d %B %Y}.
- **But it protects six hours at a time, not the investment.** The floor follows the price down, so a slow fall goes straight through it.
- **And it trades {turnover:.0f} times its value a year.** Fees and slippage cost {trading:.1f}% a year, on top of {funding_c:.1f}% of funding.

## headline

Over {years:.1f} years of minutes, {start} to {end}:

- **Return and risk.** The overlay returned {ret[CPPI]:.1f}% a year against {ret[Hold]:.1f}% for the perp held throughout. Its Sharpe ratio is {sharpe[CPPI]:.2f} against {sharpe[Hold]:.2f}. Its maximum drawdown is {mdd[CPPI]:.0f}%, against {mdd[Hold]:.0f}%: the overlay did not reduce it.
- **Costs.** The overlay traded {trades_per_day:.0f} times a day, and {turnover:.0f} times its own value each year. At 6 basis points a trade that is {trading:.1f}% a year in fees and slippage. Funding took {funding_c:.1f}% a year, against {funding_h:.1f}% for the perp held at full exposure: the overlay was {exposure:.0f}% invested on average, so it paid almost as much.
- **The worst days.** The average loss on the worst 2.5% of days is {es[CPPI]:.1f}% for the overlay and {es[Hold]:.1f}% for the perp. The overlay softens a bad day, a little.

## protection

What the overlay promises, it delivers.

- **The floor.** The account closed a minute below its floor {breaches} times, by {worst_breach:.2f}% of the floor at worst. The largest one-minute fall of the perp in the sample is {worst_minute:.1f}%, well inside the {gap:.0f}% a multiplier of 10 can absorb. Both breaches come from the band: near the floor the target exposure is small, and five points above it is a much larger multiple of the cushion.
- **No cash-lock.** The longest spell below 10% exposure lasted {longest_out:.1f} hours. The overlay was fully invested, at 95% or more, {full:.0f}% of the time.
- **The counterfactual.** Anchor the floor on the all-time high instead, as the classical drawdown floor does, and the account sat in cash from {locked:%-d %B %Y}, {out_share:.0f}% of the sample, and earned {ret[All-time high]:.1f}% a year.

What it does not promise is the problem. The floor is 90% of the high of the last six hours, so a loss is bounded at about 10% per six hours, and nothing bounds the next six. The overlay's maximum drawdown ran from {dd_from:%B %Y} to {dd_to:%B %Y}: Bitcoin fell slowly enough for the floor to follow it all the way down.

## takeaways

1. A rolling floor solves cash-lock. The overlay never stayed out of the market for more than {longest_out:.1f} hours.
2. Its guarantee holds at the scale it is written for: {breaches} breaches of the floor in {years:.1f} years, the worst {worst_breach:.2f}% of the floor.
3. That scale is six hours. Over the whole sample the maximum drawdown is {mdd[CPPI]:.0f}%, against {mdd[Hold]:.0f}% for holding the perp.
4. Rebalancing within five points of a target that moves ten times as fast as the cushion means trading {turnover:.0f} times the account a year, and {trading:.1f}% a year in fees and slippage.
5. Net of costs the base case returned {ret[CPPI]:.1f}% a year against {ret[Hold]:.1f}%, with a Sharpe ratio of {sharpe[CPPI]:.2f} against {sharpe[Hold]:.2f}. It is not a better risk-adjusted holding than the perp.

## practical

1. **What it does.** A rolling CPPI is an intraday crash brake that re-engages on its own: it cuts exposure within minutes of a fall and is back in the market within hours.
2. **What it does not do.** It is not drawdown control. An investor who needs a bound on the loss from the top needs a longer memory for the floor, and pays for it in time out of the market.
3. **Where the money goes.** At a fixed five-point band the trading bill, {trading:.1f}% a year, is larger than anything the brake saves. The width of the band and the length of the window have to be set from the market, not by default. That is posts 2 and 4.

## post

# Post 1 draft

Does a rolling CPPI make Bitcoin a better risk-adjusted holding? Not as usually specified.

A CPPI keeps the account above a floor by holding a multiple of the cushion in the risky asset. Anchor the floor on the all-time high and the first 10% fall locks the account in cash for good. On the Bitcoin perp, from {locked:%-d %B %Y}.

A rolling CPPI anchors the floor on the high of a recent window instead:

- floor = 90% of the highest value of the last 6 hours
- exposure = 10 x (value - floor), at most 100%

At a new high the account is fully invested. It trades only when exposure leaves a band of 5 points around the target. Binance USDT-margined perp, 1-minute bars, {start} to {end}, 6 bp a trade and the funding actually paid.

What it delivers:
- The floor held. {breaches} breaches in {years:.1f} years, the worst {worst_breach:.2f}% of the floor.
- No cash-lock. Longest spell below 10% exposure: {longest_out:.1f} hours.

What it costs:
- {turnover:.0f} times its value traded a year, {trades_per_day:.0f} trades a day.
- Fees and slippage: {trading:.1f}% a year. Funding: {funding_c:.1f}% a year.

The result, net of all of it:
- Rolling CPPI: {ret[CPPI]:.1f}% a year, Sharpe {sharpe[CPPI]:.2f}, max drawdown {mdd[CPPI]:.0f}%.
- Holding the perp: {ret[Hold]:.1f}% a year, Sharpe {sharpe[Hold]:.2f}, max drawdown {mdd[Hold]:.0f}%.

Why: the guarantee is written over six hours. A loss is bounded at about 10% per window, and nothing bounds the next one. From {dd_from:%B %Y} to {dd_to:%B %Y} Bitcoin fell slowly enough for the floor to follow it down.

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
