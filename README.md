<p align="center">
  <img src="figures/01_equity_exposure.png" alt="Bitcoin perpetual, January 2020 to May 2026, net of costs: the rolling CPPI with a 6-hour floor against holding the perp and against a floor on the all-time high, with the overlay's daily exposure underneath" width="520">
</p>

<h1 align="center">Overlays on crypto perpetuals</h1>

<p align="center">
  The code and notebooks behind a nine-part LinkedIn series on drawdown-controlled overlays,<br>
  a rolling CPPI and a rolling option-based portfolio insurance, run on Binance perpetual futures net of every cost.
</p>

<p align="center">
  <a href="https://www.linkedin.com/in/pascal-lemieux/">Follow the series on LinkedIn</a> ·
  <a href="#the-series">Posts</a> ·
  <a href="#run-it-yourself">Run it</a> ·
  <a href="#how-the-code-is-organised">Code</a>
</p>

---

> Pascal Lemieux is a quant with 15+ years across J.P. Morgan, RBC, Société Générale and First Abu Dhabi Bank, spanning structured products, derivatives pricing and volatility modelling. He now focuses on digital-asset derivatives: crypto options, volatility surfaces and hedging, including deep reinforcement learning for hedging and execution, work he began as co-founder of Affresco. M.Sc. Financial Mathematics, Bayes Business School. [LinkedIn](https://linkedin.com/in/pascal-lemieux)

This series builds drawdown-controlled overlays on Binance perpetual futures and tests them on market data, net of fees, slippage and the funding actually paid. Parameters come from measured market behaviour or from theory, never from a grid search, and every estimate uses past data only. Every post asks the same question of a different design choice: **what does the protection cost, and what does it buy?** The last six months of data, June to November 2026, are locked away by the data loaders and opened once, in the final post, to score every approach of the series on data none of them has seen.

It follows [Jumps in financial time series](https://github.com/PascalLemieux/jumps), which found that the largest moves in crypto are multi-minute slides rather than gaps. That is what makes a minute-by-minute overlay worth testing.

## The series

| # | Post | Question it answers | Code |
|:-:|------|---------------------|------|
| 1 | **A CPPI that never gets cash-locked** | Is a rolling CPPI on the Bitcoin perp a better risk-adjusted holding than the perp itself? | [notebook](notebooks/01_rolling_cppi.ipynb) · [draft](posts/01_post.md) |
| 2 | **What it costs and what it protects** | How wide should the trading band be, and what does the overlay protect against? | [notebook](notebooks/02_costs_and_protection.ipynb) · [draft](posts/02_post.md) |
| 3 | **Financing the exposure** | Coins, or perps with the cash in a money market fund, and how much margin? | [notebook](notebooks/03_financing.ipynb) · [draft](posts/03_post.md) |
| 4 | **Two clocks** | Which reaction time sets the multiplier, and which regime length sets the window? | [notebook](notebooks/04_two_clocks.ipynb) · [draft](posts/04_post.md) |
| 5 | **Protecting a basket** | One overlay on the basket, or a basket of protected coins? | [notebook](notebooks/05_basket.ipynb) · [draft](posts/05_post.md) |
| 6 | **Regime features** | Which observable features help to run an overlay, on coins a model has never seen? | [notebook](notebooks/06_regime_features.ipynb) · [draft](posts/06_post.md) |
| 7 | **The RL agent on CPPI** | Does a reinforcement-learning agent beat the simple rules? | [notebook](notebooks/07_rl_agent.ipynb) · [draft](posts/07_post.md) |
| 8 | **OBPI: classical models and an agent on top** | Leland, Whalley-Wilmott, and what a learned correction adds | coming |
| 9 | **Memory, architectures and overfitting** | Does learned memory help, and which approach wins on six months nothing has seen? | coming |

### Post 1 in one picture

A rolling CPPI anchors its floor on the highest value of the last six hours, so it never gets locked in cash the way a floor on the all-time high does. Its floor holds minute by minute. But the protection is written over six hours, and a slow fall goes straight through it:

<p align="center">
  <img src="figures/01_equity_exposure.png" alt="Equity curves of the rolling CPPI, the perp held throughout and the floor on the all-time high, with the overlay's exposure each day" width="520">
</p>

The strategy, for reference (LinkedIn does not render LaTeX, so these are exported as images from the notebook):

| Rolling high | Floor and cushion | Exposure |
|:-:|:-:|:-:|
| ![Peak](figures/01_eq_peak.png) | ![Floor](figures/01_eq_floor.png) | ![Exposure](figures/01_eq_exposure.png) |

## Run it yourself

```bash
git clone https://github.com/PascalLemieux/overlays.git && cd overlays
conda create -n overlays python=3.11 -y && conda activate overlays   # or any virtualenv
pip install -r requirements.txt
jupyter lab notebooks/
```

The first run of a notebook downloads 1-minute klines and funding rates of USDT-margined
perpetuals from Binance's public archive at [`data.binance.vision`](https://data.binance.vision)
(no API key), checks each file against the checksum published with it, and caches it as
parquet under `data/`, which is git-ignored. Bitcoin from January 2020 is about 150 MB.
Post 3 adds 13-week Treasury bill yields from the US Treasury's public auction results (no key). Post 4
reads tick trades from the same Binance archive, one day at a time and only on the 17 days that can hold the
worst sub-minute moves: about 400 MB, where the full Bitcoin tick history would be 46 GB zipped. Post 5 adds
1-minute bars for ten coins, chosen by a rule from the archive's own listing: about 1.5 GB.
Posts 6 and 7 compute their features and the agent's arrays from those bars and cache them under `data/`
(about 0.6 GB). Post 7 trains twenty agents (two rounds of ten seeds) on the CPU, about ten minutes a round
on a 32-core machine, and saves them under `data/models/`; later runs load them.

```python
from overlays import data, engine, metrics

bars = data.load_perp("BTCUSDT")                 # 1-minute OHLCV, January 2020 to May 2026
funding = data.load_funding("BTCUSDT")           # every funding payment
close = data.minute_close(bars)                  # a full minute grid, stamped at the close

cppi = engine.cppi(close, funding, alpha=0.90, m=10, window=360, band=0.05)
hold = engine.buy_and_hold(close, funding)
metrics.table({"CPPI": cppi, "Hold": hold})      # return, Sharpe, drawdown, costs, floor breaches
```

`data.load_perp(..., end="2026-06")` raises an error: the series holdout is opened only with `holdout=True`.

## How the code is organised

```
notebooks/   one notebook per post; each regenerates its figures and its post draft
  text/      the sentences that quote results, filled in from the tables when the notebook runs
posts/       the LinkedIn post drafts, written by the notebooks
figures/     exported charts and equation images, sized for LinkedIn (1680 x 1200)
tests/       known-answer tests for the backtest engine and the holdout lock (python -m pytest tests)
tools/       stamp_headers.py rewrites the shared header of every notebook
src/overlays/
  data.py      Binance perp archive: klines, funding, tick trades, checksums, the holdout lock;
               13-week Treasury bill yields from the US Treasury's auction results
  engine.py    the backtest loop: rolling CPPI, constant mix, holding the perp; costs, and the
               no-trade band, fixed or Whalley-Wilmott
  basket.py    the 1/N basket, the CPPI on a basket, the basket of CPPI coins
  clocks.py    the fast clock (worst move between trades, down to ticks) and the slow clock
               (volatility half-life by Rogers-Satchell, drawdown durations, variance ratio)
  features.py  regime features and the two forecast targets, every four hours, standardised per coin
  forecast.py  walk-forward and leave-one-coin-out forecasts; multiplier and window from them
  rl.py        the agent's environment (the overlay between two decisions), training over seeds, evaluation
  metrics.py   return, risk, cost drag by component, floor breaches
  series.py    the list of posts, the notebook header, text written from tables
  plotting.py  the series' figure style and chart helpers
```

The package is deliberately small and dependency-light (numpy, pandas, scipy, matplotlib,
pyarrow, and numba for the bar-by-bar loop), plus scikit-learn for post 6 and Stable-Baselines3 with
PyTorch for post 7. It is not published on PyPI; the notebooks add `src/` to the path.

## References

- Grossman, S. J. and Zhou, Z. (1993). Optimal investment strategies for controlling drawdowns. *Mathematical Finance*, 3(3), 241-276. [doi:10.1111/j.1467-9965.1993.tb00044.x](https://doi.org/10.1111/j.1467-9965.1993.tb00044.x)
- Estep, T. and Kritzman, M. (1988). TIPP: Insurance without complexity. *Journal of Portfolio Management*, 14(4), 38-42. [doi:10.3905/jpm.1988.409172](https://doi.org/10.3905/jpm.1988.409172)
- Whalley, A. E. and Wilmott, P. (1997). An asymptotic analysis of an optimal hedging model for option pricing with transaction costs. *Mathematical Finance*, 7(3), 307-324. [doi:10.1111/1467-9965.00034](https://doi.org/10.1111/1467-9965.00034)
- Black, F. and Perold, A. F. (1992). Theory of constant proportion portfolio insurance. *Journal of Economic Dynamics and Control*, 16(3-4), 403-426. [doi:10.1016/0165-1889(92)90043-E](https://doi.org/10.1016/0165-1889(92)90043-E)
- He, S., Manela, A., Ross, O. and von Wachter, V. (2022). Fundamentals of perpetual futures. [arXiv:2212.06888](https://arxiv.org/abs/2212.06888)
- Lo, A. W. and MacKinlay, A. C. (1988). Stock market prices do not follow random walks: evidence from a simple specification test. *Review of Financial Studies*, 1(1), 41-66. [doi:10.1093/rfs/1.1.41](https://doi.org/10.1093/rfs/1.1.41)
- Cont, R. and Tankov, P. (2009). Constant proportion portfolio insurance in the presence of jumps in asset prices. *Mathematical Finance*, 19(3), 379-401. [doi:10.1111/j.1467-9965.2009.00377.x](https://doi.org/10.1111/j.1467-9965.2009.00377.x)
- Leland, H. E. (1999). Optimal portfolio management with transactions costs and capital gains taxes. Research Program in Finance Working Paper, UC Berkeley. [escholarship.org/uc/item/0fw6k0hm](https://escholarship.org/uc/item/0fw6k0hm)

- Corsi, F. (2009). A simple approximate long-memory model of realized volatility. *Journal of Financial Econometrics*, 7(2), 174-196. [doi:10.1093/jjfinec/nbp001](https://doi.org/10.1093/jjfinec/nbp001)
- Andersen, T. G., Bollerslev, T., Diebold, F. X. and Labys, P. (2003). Modeling and forecasting realized volatility. *Econometrica*, 71(2), 579-625. [doi:10.1111/1468-0262.00418](https://doi.org/10.1111/1468-0262.00418)
- Haarnoja, T., Zhou, A., Abbeel, P. and Levine, S. (2018). Soft actor-critic: off-policy maximum entropy deep reinforcement learning with a stochastic actor. *ICML 2018*. [arXiv:1801.01290](https://arxiv.org/abs/1801.01290)
- Buehler, H., Gonon, L., Teichmann, J. and Wood, B. (2019). Deep hedging. *Quantitative Finance*, 19(8), 1271-1291. [arXiv:1802.03042](https://arxiv.org/abs/1802.03042)

## License

MIT. See [LICENSE](LICENSE). If you use the code or figures, a link back is appreciated.
