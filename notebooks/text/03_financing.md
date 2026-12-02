# Text of notebook 3

The sentences of `03_financing.ipynb` that quote results. The notebook fills in every `{...}` from
its own tables when it runs and shows each block under the cell that computed the numbers. Edit the wording
here, never the numbers. A block starts at a `## key` line.

## claim

- **Financing exposure through the perp cost {neg_spread:.1f}% a year more than holding coins, on average.** From {start} to {end} Bitcoin funding averaged {funding_mean:.1f}% a year against {yield_mean:.1f}% for 13-week Treasury bills. The spread was positive on {share_pos:.0f}% of days.
- **The cost is a state variable.** After a 30-day rise of more than 10%, the perp cost {up_cost:.1f}% a year more than the bill yield. After a fall of more than 10% it cost {down_cost:.1f}%.
- **The margin is what decides the yield.** A plain long perp needs a buffer of {buf[perp_worst][1440]:.0f}% of its notional to survive the worst day without a top-up, and {buf[perp_worst][1]:.0f}% if collateral can be moved within a minute. At the bill yield of the sample that is {bps[perp_worst][1440]:.0f} against {bps[perp_worst][1]:.0f} basis points a year of yield given up. The CPPI's floor caps its buffer at {buf[cppi_worst][1440]:.0f}% for a day.

## spread

Over {years:.1f} years, {start} to {end}:

- **Funding** averaged {funding_mean:.1f}% a year, against a baseline of {baseline:.2f}%: the 0.01% every eight hours the exchange charges when the perp trades close to the index. By year it ranged from {fund_low:.1f}% in {fund_low_year} to {fund_high:.1f}% in {fund_high_year}.
- **The bill yield** averaged {yield_mean:.1f}%, from {yield_low:.2f}% in {yield_low_year} to {yield_high:.1f}% in {yield_high_year}.
- **The spread**, yield minus funding, averaged {spread_mean:.1f}% a year and was positive on {share_pos:.0f}% of days.

So route B paid, on average, {neg_spread:.1f}% a year more than route A on every unit of exposure, before the margin buffer. Only in {pos_years} did the perp finance exposure more cheaply than the bill yield.

## regimes

By the state of the market over the previous 30 days, known at the start of each day:

- after a rise of more than 10%, funding ran at {regime_funding[Up]:.1f}% a year and the spread at {regime_spread[Up]:.1f}%, positive on {regime_pos[Up]:.0f}% of days;
- within 10% either way: {regime_funding[Flat]:.1f}%, {regime_spread[Flat]:.1f}%, {regime_pos[Flat]:.0f}%;
- after a fall of more than 10%: {regime_funding[Down]:.1f}%, {regime_spread[Down]:.1f}%, {regime_pos[Down]:.0f}%.

Funding is the price of leverage set by the crowd that wants it. It is high after rallies, when longs crowd in, and falls to the bill yield or below after a sell-off. A rolling CPPI is most exposed after rallies and least after falls, so it pays the dear rate: the overlay of post 2 paid {cppi_rate:.1f}% a year of funding per unit of average exposure, against {funding_mean:.1f}% for the perp held throughout.

## margin

The buffer is the worst loss before collateral can be topped up, as a share of the account. Everything above it can sit in the fund.

- **Plain long perp.** Worst case: {buf[perp_worst][1]:.1f}% within a minute, {buf[perp_worst][60]:.0f}% within an hour, {buf[perp_worst][1440]:.0f}% within a day. At the 99.9th percentile of all starting minutes: {buf[perp_999][1]:.1f}%, {buf[perp_999][60]:.1f}% and {buf[perp_999][1440]:.0f}%.
- **Rolling CPPI.** Worst case: {buf[cppi_worst][1]:.1f}% within a minute, {buf[cppi_worst][60]:.1f}% within an hour, {buf[cppi_worst][1440]:.0f}% within a day. Up to {cap_hours:.0f} hours the floor holds it close to 10%: the overlay sells as the price falls, so it needs no top-up to cut its own risk.
- **The worst windows** start between {worst_first:%-d} and {worst_last:%-d %B %Y}{exceptions}. The day that needed a {buf[perp_worst][1440]:.0f}% buffer contains the fifteen minutes that needed {buf[perp_worst][15]:.0f}%: crashes unfold over minutes, so a fast top-up removes most of the buffer.

At the average bill yield of the sample, {yield_mean:.1f}%, moving collateral within a minute instead of within a day is worth {value_perp:.0f} basis points a year on a plain long perp, and {value_cppi:.0f} on the CPPI.

## takeaways

1. Holding exposure through the perp instead of coins costs the funding rate and earns the bill yield on the cash freed. On Bitcoin, {start} to {end}, the difference averaged {spread_mean:.1f}% a year.
2. The difference is a state variable: {up_cost:.1f}% a year against the perp after rallies, {down_cost:.1f}% after sell-offs.
3. A rolling CPPI holds the perp when it is dearest and paid {cppi_rate:.1f}% a year per unit of exposure.
4. The margin buffer is set by the time it takes to move collateral: {buf[perp_worst][1]:.0f}% at one minute and {buf[perp_worst][1440]:.0f}% at one day for a plain long perp; {buf[cppi_worst][1]:.0f}% and {buf[cppi_worst][1440]:.0f}% for the CPPI.
5. Near-instant collateral is worth {value_perp:.0f} basis points a year on a plain long perp at the sample's bill yield. The CPPI needs less margin to start with, so it gains {value_cppi:.0f}.

## practical

1. **The financing decision is not made once.** Over the sample the perp was the dearer route on {neg_share:.0f}% of days, and the cheaper one mainly after sell-offs. An investor who can hold either should treat the spread as a signal, not a constant.
2. **Collateral speed has a price.** At the sample's average bill yield, moving margin within a minute rather than within a day is worth {value_perp:.0f} basis points a year on a plain long perp. It is a concrete number to set against the cost of the infrastructure that makes it possible.
3. **The overlay needs less margin.** Its floor caps the loss for hours at a time, so its buffer is {buf[cppi_worst][60]:.0f}% at an hour, against {buf[perp_worst][60]:.0f}% for the plain perp.

## post

# Post 3 draft

Coins or perps? The cost of financing crypto exposure is not a constant.

Two ways to hold exposure E in an account of value V:
A. Buy E of coins. The rest of the cash earns the bill yield y.
B. Hold E of perps. Pay funding f on E. Everything except a margin buffer H earns y.

B minus A = E (y - f) - H y

So the choice is the spread between the bill yield and funding, and the size of the margin buffer.

The spread, Bitcoin perp on Binance and 13-week US Treasury bills, {start} to {end}:
- Funding averaged {funding_mean:.1f}% a year; bills {yield_mean:.1f}%.
- The perp cost {neg_spread:.1f}% a year more on average, and was cheaper on only {share_pos:.0f}% of days.
- After a 30-day rally of 10%+: {up_cost:.1f}% a year dearer. After a 10%+ fall: {down_cost:.1f}%.

Funding is the market's price of leverage. It is high when longs crowd in and drops to the bill yield after a sell-off. A rolling CPPI holds most exposure after rallies, so it pays the dear rate: {cppi_rate:.1f}% a year per unit of exposure.

The buffer is the worst loss before collateral can be topped up:
- Top-up within 1 minute: {buf[perp_worst][1]:.0f}% of notional for a plain long perp
- Within 1 hour: {buf[perp_worst][60]:.0f}%
- Within 1 day: {buf[perp_worst][1440]:.0f}%

The worst windows start between {worst_first:%-d} and {worst_last:%-d %B %Y}. Crashes unfold over minutes, so fast collateral removes most of the buffer. A CPPI sells as it falls: its buffer is {buf[cppi_worst][60]:.0f}% at an hour, {buf[cppi_worst][1440]:.0f}% at a day.

In practice:
1. Perps vs coins is a state-dependent decision. The spread is a signal, not a constant.
2. Collateral that moves within a minute instead of a day is worth {value_perp:.0f} bp a year on a long perp at the sample's average bill yield.
3. The overlay's floor caps its own margin need.

On the economics of perpetual futures and their funding: He, Manela, Ross and von Wachter (2022).
https://arxiv.org/abs/2212.06888

Notebook and code: https://github.com/PascalLemieux/overlays

Next: two clocks, a fast one for the multiplier and a slow one for the window.

#quant #crypto #perpetualfutures #riskmanagement

---

Images to attach, in order: figures/03_margin_latency.png (hero), figures/03_carry_spread.png. Equation image figures/03_eq_routes.png if a carousel is used.
