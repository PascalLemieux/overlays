# Text of notebook 4

The sentences of `04_two_clocks.ipynb` that quote results. The notebook fills in every `{...}` from
its own tables when it runs and shows each block under the cell that computed the numbers. Edit the wording
here, never the numbers. A block starts at a `## key` line.

## claim

- **The fast clock caps the multiplier.** The worst one-minute fall of the Bitcoin perp, close to close, is {close_worst[1]:.1f}%: a multiplier of {close_m[1]:.0f} at most for an overlay that trades every minute. On trades, any sixty seconds, it is {tick_worst[60]:.1f}%, a multiplier of {tick_m[60]:.1f}. Even at one second the worst fall is {tick_worst[1]:.1f}%: no reaction speed makes a multiplier above {tick_m[1]:.0f} safe.
- **The slow clock is longer than six hours.** A shock to volatility takes {hl_median:.0f} hours to fade by half at the median, between {hl_q1:.0f} and {hl_q3:.0f} hours half the time. The six-hour window of posts 1 and 2 forgets faster than the market does.
- **Both clocks together change little.** Net of costs, the adaptive overlay returned {ret[Adaptive]:.1f}% a year with a Sharpe ratio of {sharpe[Adaptive]:.2f} and a maximum drawdown of {mdd[Adaptive]:.0f}%; the fixed one {ret[Base]:.1f}%, {sharpe[Base]:.2f} and {mdd[Base]:.0f}%. Neither beats the constant mix at the same exposure.

## fast

The safe multiplier at each reaction time is one over the worst fall between two trades.

- **From 1-minute closes.** Worst fall over one minute: {close_worst[1]:.1f}%, a multiplier of {close_m[1]:.1f}. Over fifteen minutes: {close_worst[15]:.0f}%, {close_m[15]:.1f}. Over an hour: {close_worst[60]:.0f}%, {close_m[60]:.1f}. Over a day: {close_worst[1440]:.0f}%, {close_m[1440]:.1f}.
- **From trades, below the minute.** Over sixty seconds starting at any second: {tick_worst[60]:.1f}%, worse than any close-to-close minute, on {tick_day[60]:%-d %B %Y}. Over ten seconds: {tick_worst[10]:.1f}%. Over one second: {tick_worst[1]:.1f}%, on {tick_day[1]:%-d %B %Y}.
- **The search is exact.** A fall within a minute must fit inside two adjacent 1-minute bars, so the largest high-to-low range of each day bounds it. The {n_days} days with the largest ranges were searched trade by trade; on every other day the bound, {next_bound:.1f}%, is below the worst one-second fall found.

The curve stops shrinking below about ten seconds: from {tick_worst[10]:.1f}% at ten seconds to {tick_worst[1]:.1f}% at one. That is the gap component of the price, the part no execution speed avoids, and it caps the multiplier at {tick_m[1]:.0f}. The worst second, {tick_day[1]:%-d %B %Y} at {tick_time:%H:%M} UTC, is not a single jump: trades printed {tick_swing:.0f}% apart within a few seconds, in both directions, as the book emptied. The overlay of post 2 breached its floor in that same minute.

The multiplier of 10 used so far sits between the two measures of the one-minute clock: inside the {close_m[1]:.0f} of the closes the backtest trades at, above the {tick_m[60]:.1f} of the trades a live overlay would face.

## slow

Three measures of how long market states last, each computed every day from the previous 30 or 60 days only:

- **Volatility half-life.** Hourly Rogers-Satchell variance over 60 days, the daily rhythm removed: the lag at which its autocorrelation halves. Median {hl_median:.0f} hours, from {hl_min:.0f} to {hl_max:.0f}. Longest in {hl_long_year}, at {hl_long:.0f} hours on average; shortest in {hl_short_year}, at {hl_short:.0f}.
- **Drawdown duration.** Over the previous 60 days, the median Bitcoin drawdown of 2% or more lasted {dd_completed:.0f} hours from peak to recovery. The time under water since the 60-day high had a median of {dd_under:.0f} hours: completed drawdowns alone understate how long the market stays down.
- **Variance ratio.** Six-hour against fifteen-minute variance, over 30 days. Average {vr_mean:.2f}; above 1.1, moves persisting, on {vr_trend:.0f}% of days; below 0.9, moves reversing, on {vr_revert:.0f}%.

The window follows the volatility half-life: the time a shock takes to fade is the time the floor should take to forget it. That link is a judgment call, not a derivation. The daily estimate is smoothed over a week and held between one hour and thirty days. Longer than a month, the floor acts like a fixed one and the cash-lock of post 1 returns. Changing a window abruptly would make the floor jump, so the floor uses a decayed maximum that forgets a peak 10% above the current value in one window. The median window comes out at {w_median:.0f} hours, against 6 in posts 1 and 2.

## trend

The variance ratio also says when the overlay earns. Against the constant mix at the same average exposure, by the variance ratio known at the start of each day:

- moves persisting (above 1.1), {trend_days} days: {regime_diff[trending]:+.1f} points a year for the overlay;
- in between, {mid_days} days: {regime_diff[middle]:+.1f} points;
- moves reversing (below 0.9), {revert_days} days: {regime_diff[reverting]:+.1f} points.

A CPPI buys after rises and sells after falls. It is paid when moves persist and pays when they reverse, and Bitcoin reverses more often than it trends at this horizon.

## both

The adaptive overlay against the fixed one of post 2, over the same {years:.1f} years, with the same band and costs:

- **Return and risk.** {ret[Adaptive]:.1f}% a year against {ret[Base]:.1f}%. Sharpe ratio {sharpe[Adaptive]:.2f} against {sharpe[Base]:.2f}. Maximum drawdown {mdd[Adaptive]:.0f}% against {mdd[Base]:.0f}%.
- **Costs.** Fees and slippage {trading[Adaptive]:.2f}% against {trading[Base]:.2f}% a year.
- **The floor.** {breaches[Adaptive]:.0f} breaches, the worst {worst_breach[Adaptive]:.2f}% of the floor, on {adaptive_breach_day:%-d %B %Y}: a fall of {breach_move:.1f}% in one minute with the exposure {breach_gap:.0f} points above its target. In March 2020 the multiplier still rested on a few weeks of history. One over the worst minute seen so far was {early_m:.0f} on the eve of the crash and {march_m:.0f} when the floor gave way by {march_short:.2f}%; it has been {late_m:.0f} since.
- **Which clock does the work.** The fast clock alone, with the six-hour window, returned {ret[Fast]:.1f}% a year with a maximum drawdown of {mdd[Fast]:.0f}%. The slow clock alone, with a multiplier of 10, returned {ret[Slow]:.1f}% with {mdd[Slow]:.0f}%: the longer memory did not help on its own.
- **The fair benchmark.** A constant {xbar:.0f}% in the perp returned {ret[Mix]:.1f}% a year, with a Sharpe ratio of {sharpe[Mix]:.2f} and a maximum drawdown of {mdd[Mix]:.0f}%.

Deriving both clocks from the market improves the overlay a little, mostly by cutting the drawdown, and the gain comes from the multiplier. It does not close the gap to holding less.

## takeaways

1. The fast clock bounds the multiplier: {close_m[1]:.0f} for an overlay that trades every minute on closes, {tick_m[60]:.1f} on trades. The backtest on closes flatters the floor.
2. Below about ten seconds the worst fall stops shrinking. {tick_worst[1]:.1f}% in one second caps the multiplier at {tick_m[1]:.0f} at any speed.
3. Volatility shocks fade with a half-life of {hl_median:.0f} hours at the median. Matching the floor's memory to it did not, on its own, improve on six hours.
4. The overlay earns when moves persist and pays when they reverse: {regime_diff[trending]:+.1f}% a year against the mix in trending states, {regime_diff[reverting]:+.1f}% in reverting ones.
5. Both clocks together: {ret[Adaptive]:.1f}% a year and a maximum drawdown of {mdd[Adaptive]:.0f}%, against {ret[Base]:.1f}% and {mdd[Base]:.0f}% for the fixed overlay. Still behind a constant {xbar:.0f}%.

## practical

1. **Execution speed sets the multiplier.** Measure the worst move over the time it actually takes to trade, on trades, not on bar closes. For Bitcoin that is {tick_m[60]:.0f} at a minute, and no more than {tick_m[1]:.0f} at any speed.
2. **Regime persistence is a measurement, not yet a rule.** A window matched to the half-life of volatility, about {hl_median:.0f} hours, returned {ret[Slow]:.1f}% a year against {ret[Base]:.1f}% for six hours. What the slow clock measures is worth more as information than as a window.
3. **The trend signal matters more than the clocks.** The overlay's results swing by {swing:.0f} points a year between trending and reverting states. That is the benchmark a learned policy will have to beat: this adaptive rule, and the information in the variance ratio.

## post

# Post 4 draft

A rolling CPPI runs on two clocks. Both can be read off the market.

The fast clock: how far can the price fall between two trades? The floor holds while no move between trades exceeds 1/m, so this caps the multiplier m.

Bitcoin perp on Binance, {start} to {end}:
- Over a day: worst fall {close_worst[1440]:.0f}%, so m below {close_m[1440]:.0f}
- Over an hour: {close_worst[60]:.0f}%, m below {close_m[60]:.1f}
- Over a minute, close to close: {close_worst[1]:.1f}%, m below {close_m[1]:.0f}
- Any sixty seconds, on trades: {tick_worst[60]:.1f}%, m below {tick_m[60]:.1f}
- One second: {tick_worst[1]:.1f}%, m below {tick_m[1]:.0f}

Below ten seconds the curve stops shrinking. That is the gap component, and no execution speed removes it. The worst second, {tick_day[1]:%-d %B %Y}, was not a jump: trades printed {tick_swing:.0f}% apart in both directions as the book emptied.

The slow clock: how long should the floor remember a peak? About as long as a volatility shock lasts. Its half-life, measured each day on the previous 60 days: {hl_median:.0f} hours at the median, not the 6 hours used so far.

The variance ratio says when the overlay earns. Against a constant mix at the same exposure:
- moves persisting: {regime_diff[trending]:+.1f} points a year
- moves reversing: {regime_diff[reverting]:+.1f} points a year

Both clocks together, no look-ahead, net of all costs:
- Adaptive: {ret[Adaptive]:.1f}% a year, Sharpe {sharpe[Adaptive]:.2f}, max drawdown {mdd[Adaptive]:.0f}%
- Fixed (m = 10, 6 hours): {ret[Base]:.1f}% a year, Sharpe {sharpe[Base]:.2f}, max drawdown {mdd[Base]:.0f}%
- Constant {xbar:.0f}% in the perp: {ret[Mix]:.1f}% a year, Sharpe {sharpe[Mix]:.2f}, max drawdown {mdd[Mix]:.0f}%

A small gain, mostly in drawdown. Still behind holding less.

In practice:
1. Set the multiplier from the worst move over the real execution time, on trades, not bar closes.
2. A floor that remembers as long as volatility shocks last did not help on its own.
3. The trend state matters more than either clock. That is what the next posts try to learn.

Variance ratio: Lo and MacKinlay (1988). Gaps and CPPI: Cont and Tankov (2009).
https://doi.org/10.1111/j.1467-9965.2009.00377.x

Notebook and code: https://github.com/PascalLemieux/overlays

Next: protecting a basket.

#quant #portfolioinsurance #crypto #riskmanagement

---

Images to attach, in order: figures/04_fast_clock.png (hero), figures/04_slow_clock.png, figures/04_both_clocks.png. Equation images in figures/04_eq_*.png if a carousel is used.
