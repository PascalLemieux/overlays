# Post 7 draft

Can a reinforcement-learning agent run a rolling CPPI better than the simple rules?

Every four hours the agent sets the overlay's two dials:
- the multiplier m, from 1 to 34
- the window of the floor's memory, from one hour to thirty days

State: the features of post 6, the cushion, the exposure, the dials in force.
Reward: log return net of fees, slippage and funding, minus any deepening of the drawdown.
Model: soft actor-critic, small network, ten seeds, trained on real 30-day blocks of nine Binance perps. A tenth coin, AVAX, is never seen in training.

What it learned: hold little. All ten agents drive m to about 1.1, in calm and stressed markets alike. Exposure about 12%. In the crash of 10 October 2025, Bitcoin fell 11% within two hours; the agents held 11% of their value in it, the fixed overlay 92%.

Validation, June 2024 to May 2025: average Sharpe 0.58 against 0.45 for the fixed overlay. Bar cleared, nothing changed.

Test, June 2025 to May 2026, run once, average across ten coins:
- Agent (median seed): Sharpe -0.27, max drawdown 14%
- Fixed overlay, m = 10: -0.22, 52%
- Adaptive rule (post 4): -0.09, 43%
- Supervised model (post 6): 0.20, 49%
- Constant mix at the agent's exposure: 0.02, 11%

Held-out AVAX: agent -0.88, fixed -0.78.

At the median seed the agent does not beat the simple rules; half the seeds do. Its drawdown is small because it holds a fraction of what the other overlays hold, and a constant mix holds the same amount more cheaply, with a smaller drawdown still.

In practice:
1. A reward is a risk preference. Penalise drawdowns and the agent holds little. Check what a static allocation does with the same preference first.
2. Benchmark every agent against a constant mix at its own exposure.
3. One validation year is not a test: a one-year Sharpe has a standard error of about one.

Soft actor-critic: Haarnoja et al. (2018). Learned hedging under costs: Buehler et al. (2019).
https://arxiv.org/abs/1801.01290

Notebook and code: https://github.com/PascalLemieux/overlays

Next: option-based portfolio insurance, the classical cost-aware hedges, and an agent on top.

#quant #reinforcementlearning #crypto #portfolioinsurance

---

Images to attach, in order: figures/07_test.png (hero), figures/07_response.png, figures/07_crash.png. Equation images in figures/07_eq_*.png if a carousel is used.
