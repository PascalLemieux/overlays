# Text of notebook 7

The sentences of `07_rl_agent.ipynb` that quote results. The notebook fills in every `{...}` from
its own tables when it runs and shows each block under the cell that computed the numbers. Edit the wording
here, never the numbers. A block starts at a `## key` line.

## claim

- **The agent learned to hold little.** Trained on nine coins with a reward that penalises any deepening of the drawdown, ten soft actor-critic agents all drive the multiplier to its floor, about {m_test:.1f}, whatever the market. The overlay then holds about {expo_avg[Agent]:.0f}% of its value in the perp.
- **That beat the fixed overlay on validation, not on test.** From June 2024 to May 2025 the agents' average Sharpe ratio across the training coins was {val_agent:.2f} at the median seed, against {val_fixed:.2f} for the fixed overlay. On the test year, June 2025 to May 2026, it was {sharpe_avg[Agent]:.2f} across the ten coins, against {sharpe_avg[Fixed]:.2f} for the fixed overlay, {sharpe_avg[Adaptive]:.2f} for the adaptive rule of post 4 and {sharpe_avg[Supervised]:.2f} for the supervised model of post 6. On the held-out coin, {held}: {sharpe_held[Agent]:.2f}.
- **Holding the same small exposure did better.** A constant mix at the agent's own exposure had an average Sharpe ratio of {sharpe_avg[Mix]:.2f} across the ten coins and {sharpe_held[Mix]:.2f} on {held}, at {cost_share:.0f}% of the agent's costs; on Bitcoin the two were close ({sharpe_btc[Mix]:.2f} and {sharpe_btc[Agent]:.2f}). What the agent learned is a smaller position, and a constant mix holds a smaller position more cheaply.

## validation

The bar, set before training: beat the fixed overlay on validation, June 2024 to May 2025, before the test year is opened.

- **Training coins.** Average Sharpe ratio across the nine coins: {val_agent:.2f} for the median seed, from {val_lo:.2f} to {val_hi:.2f} across seeds; {val_seeds_beat} of {n_seeds} seeds beat the fixed overlay's {val_fixed:.2f}.
- **Held-out coin.** On {held}: {val_held:.2f} for the median seed, against {val_held_fixed:.2f} for the fixed overlay.

The first set-up cleared it, so the reward, the features and the range of the dials were left as they were.

## learned

What the ten final agents do:

- **The multiplier sits at its floor.** From the starting dials, the targeted multiplier is {m_norm:.2f} when volatility is at the coin's norm, {m_calm:.2f} when it is two standard deviations below and {m_stress:.2f} two above. The variance ratio barely moves it: {m_vr_low:.2f} when it is low, {m_vr_high:.2f} when it is high. Over the test year, across coins and seeds, the multiplier in force had a median of {m_test:.2f} and stayed below {m_test_hi:.1f} 95% of the time. With a multiplier near one, the exposure is the cushion: about 10% of the value at a peak.
- **The window has no consistent rule.** At the coin's norm, the middle half of seeds target windows from {w_iqr_lo:.0f} to {w_iqr_hi:.0f} hours. Over the test year the window in force ranged from {w_test_lo:.0f} to {w_test_hi:.0f} hours (5th to 95th percentiles), with a median of {w_test:.0f}. With so little at risk, the window changes little in the account, and the agents did not learn a common use for it.
- **Through the crash of 10 October 2025** Bitcoin fell {crash_fall:.0f}% from 20:00 UTC to its low within two hours. The agents held {crash_expo_agent:.0f}% of their value in it as the evening began (median of ten seeds), against {crash_expo_fixed:.0f}% for the fixed overlay. From 18:00 to 06:00 the next morning the agents lost {crash_loss_agent:.1f}%, the fixed overlay {crash_loss_fixed:.1f}%. The agents were protected by being out, not by reacting.

The reward taught the agents that, net of costs, the cheapest way to avoid deepening a drawdown is to hold little. Nothing in the state told them when holding more would pay: the trend state decides that (post 4), and the features do not forecast it (post 6).

## test

The test year, June 2025 to May 2026, run once. Net of all costs:

- **Bitcoin.** Sharpe ratio: agent {sharpe_btc[Agent]:.2f}, fixed overlay {sharpe_btc[Fixed]:.2f}, adaptive rule {sharpe_btc[Adaptive]:.2f}, supervised model {sharpe_btc[Supervised]:.2f}, constant mix at the agent's exposure {sharpe_btc[Mix]:.2f}. Maximum drawdown: {mdd_btc[Agent]:.0f}% for the agent, {mdd_btc[Fixed]:.0f}% for the fixed overlay, {mdd_btc[Supervised]:.0f}% for the supervised model. Return: {ret_btc[Agent]:.1f}% for the agent, {ret_btc[Fixed]:.1f}% for the fixed overlay.
- **Average across the ten coins.** Sharpe ratio: agent {sharpe_avg[Agent]:.2f} (from {seed_sharpe_lo:.2f} to {seed_sharpe_hi:.2f} across seeds; {seeds_beat_fixed} of {n_seeds} seeds above the fixed overlay), fixed {sharpe_avg[Fixed]:.2f}, adaptive {sharpe_avg[Adaptive]:.2f}, supervised {sharpe_avg[Supervised]:.2f}, constant mix {sharpe_avg[Mix]:.2f}. Maximum drawdown: {mdd_avg[Agent]:.0f}% for the agent against {mdd_avg[Fixed]:.0f}% for the fixed overlay.
- **{held}, never seen in training.** Agent {sharpe_held[Agent]:.2f}, fixed {sharpe_held[Fixed]:.2f}, adaptive {sharpe_held[Adaptive]:.2f}, supervised {sharpe_held[Supervised]:.2f}, constant mix {sharpe_held[Mix]:.2f}.
- **Costs.** The agent's costs, funding included, came to {cost_avg[Agent]:.2f}% a year on average, against {cost_avg[Mix]:.2f}% for the constant mix at the same exposure. Near a multiplier of one, the band of post 2 is narrow: the agent's overlay traded {agent_trades:,.0f} times over the year at the median, the constant mix {mix_trades:,.0f}.

At the median seed, the agent does not beat the fixed overlay on the test year: not on Bitcoin, not on the average of the ten coins, not on the held-out coin. Half the seeds do and half do not, which is what no edge looks like. It does not beat the adaptive rule either. Of the four overlays it has by far the smallest drawdown, because it holds a fraction of what the others hold; the constant mix at the same exposure has a smaller one still. Among the overlays, the supervised model of post 6 had the best year.

## takeaways

1. With a reward that penalises deeper drawdowns, the agents learned one thing: hold little. The multiplier sits near its floor of one, in calm and stressed markets alike.
2. That beat the fixed overlay on validation ({val_agent:.2f} against {val_fixed:.2f}), but not on the test year ({sharpe_avg[Agent]:.2f} against {sharpe_avg[Fixed]:.2f} across ten coins; {sharpe_held[Agent]:.2f} against {sharpe_held[Fixed]:.2f} on the held-out coin).
3. A constant mix at the agent's exposure beat the agent on the test year across the ten coins, {sharpe_avg[Mix]:.2f} against {sharpe_avg[Agent]:.2f}, at {cost_share:.0f}% of its costs, and on {held}; on Bitcoin they were close.
4. The agents did not learn a consistent use for the window: at the same state, the middle half of seeds target anything from {w_iqr_lo:.0f} to {w_iqr_hi:.0f} hours.

## practical

1. **A reward is a risk preference.** A drawdown penalty of one tells the agent that a loss which deepens the drawdown costs twice as much. Its answer, hold little, is a fair answer to that preference. Before training an agent, write the preference down as a number and check what a static allocation does with it.
2. **Benchmark every agent against a constant mix at its own exposure.** On drawdown alone, the agent beats every other overlay. Against a constant mix holding the same amount, it adds cost and, across the ten coins, loses.
3. **One validation year is not a test.** The agents beat the fixed overlay on validation and lost to it the following year. Over one year, a Sharpe ratio has a standard error of about one.

## post

# Post 7 draft

Can a reinforcement-learning agent run a rolling CPPI better than the simple rules?

Every four hours the agent sets the overlay's two dials:
- the multiplier m, from 1 to 34
- the window of the floor's memory, from one hour to thirty days

State: the features of post 6, the cushion, the exposure, the dials in force.
Reward: log return net of fees, slippage and funding, minus any deepening of the drawdown.
Model: soft actor-critic, small network, ten seeds, trained on real 30-day blocks of nine Binance perps. A tenth coin, {held}, is never seen in training.

What it learned: hold little. All ten agents drive m to about {m_test:.1f}, in calm and stressed markets alike. Exposure about {expo_avg[Agent]:.0f}%. In the crash of 10 October 2025, Bitcoin fell {crash_fall:.0f}% within two hours; the agents held {crash_expo_agent:.0f}% of their value in it, the fixed overlay {crash_expo_fixed:.0f}%.

Validation, June 2024 to May 2025: average Sharpe {val_agent:.2f} against {val_fixed:.2f} for the fixed overlay. Bar cleared, nothing changed.

Test, June 2025 to May 2026, run once, average across ten coins:
- Agent (median seed): Sharpe {sharpe_avg[Agent]:.2f}, max drawdown {mdd_avg[Agent]:.0f}%
- Fixed overlay, m = 10: {sharpe_avg[Fixed]:.2f}, {mdd_avg[Fixed]:.0f}%
- Adaptive rule (post 4): {sharpe_avg[Adaptive]:.2f}, {mdd_avg[Adaptive]:.0f}%
- Supervised model (post 6): {sharpe_avg[Supervised]:.2f}, {mdd_avg[Supervised]:.0f}%
- Constant mix at the agent's exposure: {sharpe_avg[Mix]:.2f}, {mdd_avg[Mix]:.0f}%

Held-out {held}: agent {sharpe_held[Agent]:.2f}, fixed {sharpe_held[Fixed]:.2f}.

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
