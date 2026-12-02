# Text of notebook 6

The sentences of `06_regime_features.ipynb` that quote results. The notebook fills in every `{...}` from
its own tables when it runs and shows each block under the cell that computed the numbers. Edit the wording
here, never the numbers. A block starts at a `## key` line.

## claim

- **The loss risk is forecastable, on coins the model has never seen.** Out of sample from {test_start}, a model estimated across ten perps forecasts the worst one-minute fall of the next four hours with {cut_loss[All ten coins]:.0f}% less error than the better of two free benchmarks. Trained on nine coins and tested on the tenth, it still cuts the error by {cut_loss[Leave one coin out]:.0f}%.
- **The trend state is not.** No feature forecasts next week's variance ratio better than the coin's own trailing average: the model is {trend_verdict} that average. The window cannot be set by a trend forecast built from these features.
- **Better forecasts did not make a better overlay.** On Bitcoin, net of costs, the overlay set by the forecasts returned {ret[Model]:.1f}% a year with a Sharpe ratio of {sharpe[Model]:.2f}, ahead of the adaptive rule of post 4 ({sharpe[Adaptive]:.2f}) but behind the fixed overlay ({sharpe[Fixed]:.2f}) and the constant mix at the same exposure ({sharpe[Mix]:.2f}).

## features

Across {n_rows:,} four-hour stamps on ten coins:

- **Loss risk follows volatility.** The features with the strongest rank correlation with the next four hours' worst minute are realised volatility over the last four hours ({rho_1:.2f}) and the last day ({rho_2:.2f}), and the worst minute of the last four hours ({rho_3:.2f}). The sign of the four-hour volatility's correlation held in all {years_rv} calendar years. Time of day matters too: the worst minute is largest after the {hour_high:02d}:00 UTC stamp and smallest after {hour_low:02d}:00, {hour_gap:.2f} standard deviations apart.
- **The trend barely follows anything.** The strongest rank correlations with next week's variance ratio are {rho_under:.2f} for the time under water and {rho_funding:.2f} for the funding rate: moves persist a little more after a long drawdown and when funding is low. Their signs held in {under_same} and {funding_same} of {n_years} years.
- **The jump measures add little.** The jump share of variance and the slide share rank in the bottom half for both targets ({rho_jump:.2f} and {rho_slide:.2f} with loss risk): whether yesterday's moves were jumps or slides says little about the next four hours.

## model

Out of sample, each quarter from {test_start} forecast by a model fitted only on data known before it ({n_forecasts:,} loss forecasts across the ten coins):

- **Loss risk.** The model cuts the forecast error of the better benchmark by {cut_loss[Bitcoin]:.0f}% on Bitcoin, {cut_loss[All ten coins]:.0f}% across the ten coins and {cut_loss[Leave one coin out]:.0f}% on coins it never saw. Most of it comes from three features: the volatility of the last four hours, the time of day and the volatility of the last day. Volatility clusters, and it has a daily rhythm.
- **Trend.** The error cut is {cut_trend[All ten coins]:.1f}% across the ten coins and {cut_trend[Leave one coin out]:.1f}% on unseen coins: the model is {trend_verdict} the coin's trailing average. Shuffling any single feature raises the error by {imp_trend_max:.1f}% at most.

The first result is the one the realised-volatility literature would predict: volatility persists, so the size of the next large move is forecastable from the last few hours, and the relation is the same across coins. The second is a negative result. With these features, the best forecast of whether next week's moves will persist or reverse is the coin's long-run average.

## overlay

On Bitcoin from {test_start}, net of costs:

- **The forecast allows a high multiplier most of the time.** The fall the floor must survive is usually small: the multiplier sits at the band's ceiling of {ceiling:.1f} in {at_ceiling:.0f}% of four-hour periods, and falls to {m_low:.0f} or below in only 5% of them. The rule of post 4 holds {m_rule_now:.1f} throughout, set by the worst minute of March 2020. The tolerance holds out of sample: the worst minute exceeded the fall allowed for in {exceed:.2f}% of four-hour periods across the ten coins, against {tolerance:.1f}% intended.
- **The trend forecast barely moves the window.** The forecast variance ratio has a median of {vr_median:.2f}, so the window is a little shorter than post 4's: a median of {w_median:.0f} hours against {w_rule_median:.0f}.
- **The result.** The model-driven overlay returned {ret[Model]:.1f}% a year, with a Sharpe ratio of {sharpe[Model]:.2f} and a maximum drawdown of {mdd[Model]:.0f}%. Run from the model that never saw Bitcoin: {ret[Unseen]:.1f}%, {sharpe[Unseen]:.2f}, {mdd[Unseen]:.0f}%. The adaptive rule of post 4: {ret[Adaptive]:.1f}%, {sharpe[Adaptive]:.2f}, {mdd[Adaptive]:.0f}%. The fixed overlay: {ret[Fixed]:.1f}%, {sharpe[Fixed]:.2f}, {mdd[Fixed]:.0f}%. The constant mix at {xbar:.0f}%: {ret[Mix]:.1f}%, {sharpe[Mix]:.2f}, {mdd[Mix]:.0f}%.

A higher multiplier turns the overlay towards a stop-loss: fully invested until the value nears the floor, then out. That is what the forecast allows, since the gap the floor must survive is small most of the time. Over this period it did not pay. The adaptive rule of post 4 did worse still: its edge over the fixed overlay in post 4 came before 2022.

## takeaways

1. The worst move of the next four hours is forecastable from recent volatility and the time of day, with {cut_loss[All ten coins]:.0f}% less error than the free benchmarks, and the forecast carries over to coins the model never saw ({cut_loss[Leave one coin out]:.0f}%).
2. Next week's trend state is not forecastable from these features. Nothing beats the coin's own trailing average.
3. The forecast says the gap risk is usually small, so the multiplier it allows mostly sits at the band's ceiling of {ceiling:.0f}: the overlay becomes a stop-loss.
4. Set by the forecasts, the overlay beat the adaptive rule of post 4 on Bitcoin, Sharpe {sharpe[Model]:.2f} against {sharpe[Adaptive]:.2f}, but not the fixed overlay ({sharpe[Fixed]:.2f}) or the constant mix at the same exposure ({sharpe[Mix]:.2f}).

## practical

1. **Forecast the gap, not the direction.** Recent volatility and the time of day forecast the next large move well enough to set the multiplier, and the relation holds across coins. That makes it usable on a coin with a short history.
2. **The gap is not what limits the overlay.** Once the multiplier follows the forecast, the binding constraint is the cost band, and the overlay turns into a stop-loss. What decides whether the overlay earns is the trend state (post 4), and these features do not forecast it.
3. **Test against the trailing average, not only the latest value.** Against the latest variance ratio, the trend model looked {cut_trend_naive:.0f}% better. Against the coin's trailing average, it is not better at all.

## post

# Post 6 draft

What does an investor running an overlay need to forecast? Not the direction of the market.

A rolling CPPI is set by two quantities:
1. The multiplier, which depends on the worst move before the next trade.
2. The window, which depends on whether moves persist or reverse.

So, two targets, forecast every four hours on ten Binance perps:
- loss risk: the worst one-minute fall over the next four hours
- trend: the variance ratio of the next seven days

Sixteen features (volatility at several horizons, the clocks of post 4, jump measures, funding, volume, time of day), each standardised against the coin's own trailing year, so one model serves all ten coins. Walk-forward, refitted quarterly, out of sample from {test_start}.

Loss risk is forecastable. Error {cut_loss[All ten coins]:.0f}% below the better of two free benchmarks (latest value, trailing average). On a coin left out of training: {cut_loss[Leave one coin out]:.0f}%. Recent volatility and the time of day do most of the work.

The trend is not. The model is {trend_verdict} the coin's trailing average. Against the latest value alone it looked {cut_trend_naive:.0f}% better: choose the benchmark carefully.

Then the overlay, on Bitcoin, from the forecasts, net of all costs:
- Model-driven: {ret[Model]:.1f}% a year, Sharpe {sharpe[Model]:.2f}, max drawdown {mdd[Model]:.0f}%
- Model never trained on Bitcoin: {ret[Unseen]:.1f}%, Sharpe {sharpe[Unseen]:.2f}
- Adaptive rule of post 4: {ret[Adaptive]:.1f}%, Sharpe {sharpe[Adaptive]:.2f}
- Fixed, m = 10: {ret[Fixed]:.1f}%, Sharpe {sharpe[Fixed]:.2f}
- Constant {xbar:.0f}% in the perp: {ret[Mix]:.1f}%, Sharpe {sharpe[Mix]:.2f}

Why no gain: the forecast says the gap is usually small, so the multiplier sits at the ceiling set by the cost band ({ceiling:.0f}) {at_ceiling:.0f}% of the time. The overlay becomes a stop-loss, and over this period a stop-loss did not pay.

In practice:
1. Forecast the gap, not the direction. It works across coins.
2. Forecasting the gap is not the binding problem. The trend is, and these features do not forecast it.
3. Benchmark against the trailing average, not just the last value.

Volatility cascades: Corsi (2009). Realised volatility forecasting: Andersen, Bollerslev, Diebold and Labys (2003).
https://doi.org/10.1093/jjfinec/nbp001

Notebook and code: https://github.com/PascalLemieux/overlays

Next: a reinforcement-learning agent on the same features.

#quant #portfolioinsurance #crypto #machinelearning

---

Images to attach, in order: figures/06_features.png (hero), figures/06_importance.png, figures/06_overlay.png. Equation images in figures/06_eq_*.png if a carousel is used.
