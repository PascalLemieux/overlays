# Post 6 draft

What does an investor running an overlay need to forecast? Not the direction of the market.

A rolling CPPI is set by two quantities:
1. The multiplier, which depends on the worst move before the next trade.
2. The window, which depends on whether moves persist or reverse.

So, two targets, forecast every four hours on ten Binance perps:
- loss risk: the worst one-minute fall over the next four hours
- trend: the variance ratio of the next seven days

Sixteen features (volatility at several horizons, the clocks of post 4, jump measures, funding, volume, time of day), each standardised against the coin's own trailing year, so one model serves all ten coins. Walk-forward, refitted quarterly, out of sample from January 2022.

Loss risk is forecastable. Error 19% below the better of two free benchmarks (latest value, trailing average). On a coin left out of training: 19%. Recent volatility and the time of day do most of the work.

The trend is not. The model is slightly worse than the coin's trailing average. Against the latest value alone it looked 27% better: choose the benchmark carefully.

Then the overlay, on Bitcoin, from the forecasts, net of all costs:
- Model-driven: 0.0% a year, Sharpe 0.19, max drawdown 61%
- Model never trained on Bitcoin: 1.4%, Sharpe 0.23
- Adaptive rule of post 4: -2.7%, Sharpe 0.10
- Fixed, m = 10: 2.9%, Sharpe 0.25
- Constant 74% in the perp: 5.4%, Sharpe 0.33

Why no gain: the forecast says the gap is usually small, so the multiplier sits at the ceiling set by the cost band (34) 63% of the time. The overlay becomes a stop-loss, and over this period a stop-loss did not pay.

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
