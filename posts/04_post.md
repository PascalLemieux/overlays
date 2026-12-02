# Post 4 draft

A rolling CPPI runs on two clocks. Both can be read off the market.

The fast clock: how far can the price fall between two trades? The floor holds while no move between trades exceeds 1/m, so this caps the multiplier m.

Bitcoin perp on Binance, January 2020 to May 2026:
- Over a day: worst fall 51%, so m below 2
- Over an hour: 24%, m below 4.2
- Over a minute, close to close: 7.1%, m below 14
- Any sixty seconds, on trades: 11.4%, m below 8.7
- One second: 6.3%, m below 16

Below ten seconds the curve stops shrinking. That is the gap component, and no execution speed removes it. The worst second, 19 May 2021, was not a jump: trades printed 11% apart in both directions as the book emptied.

The slow clock: how long should the floor remember a peak? About as long as a volatility shock lasts. Its half-life, measured each day on the previous 60 days: 17 hours at the median, not the 6 hours used so far.

The variance ratio says when the overlay earns. Against a constant mix at the same exposure:
- moves persisting: +9.2 points a year
- moves reversing: -9.4 points a year

Both clocks together, no look-ahead, net of all costs:
- Adaptive: 15.4% a year, Sharpe 0.57, max drawdown 60%
- Fixed (m = 10, 6 hours): 14.5% a year, Sharpe 0.55, max drawdown 67%
- Constant 60% in the perp: 21.4% a year, Sharpe 0.71, max drawdown 59%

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
