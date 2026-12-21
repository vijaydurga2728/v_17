# Cycle 34: conditional overnight reversal after closing order imbalance — research specification

Date: 2026-12-21. Status: **STOPPED by the owner 2026-12-21 (option C).** The conditioning variable cannot be
measured with v17 data (section 3). Sections 4-7 were never approved and never run. See `out/c34/VERDICT.md`.
No signal has been computed and no return has been examined. The only data inspected so far are the
volume fields (section 3), to test whether the conditioning variable can be measured.

Owner approval of H1 (2026-12-21) is research-only: no backtest, no execution, no `GATE_PASSED` change.

## 1. Original paper: methodology as written

Source: Boyarchenko, N., Larsen, L. C. & Whelan, P., "The Overnight Drift", NY Fed Staff Report 917
(February 2020, revised August 2022); published in the Review of Financial Studies 36(9), 2023.
Text extracted from the official PDF (https://www.newyorkfed.org/medialibrary/media/research/staff_reports/sr917.pdf).
Page and section references are to that PDF.

- **Instrument and data (section I):** S&P 500 E-mini futures (ES), front contract. Tick-by-tick trades
  and quotes from Refinitiv DataScope Select, plus CME data. Timestamps in milliseconds, UT, converted to
  ET. Sample: January 5, 1998 to December 31, 2020.
- **Returns (section II):** "Returns are computed from mid quotes of best bid-offers."
- **Drift window:** 2:00-3:00 ET, the European open. Mean about 3.7% annualised (1.48 bp per day).
  2:00-3:00 is the only hour that stays significant in the full sample and in the subsamples
  (1998-2010 and 2011-2020).
- **Trade signing (section I):** "We identify the direction of trades by comparing the trade price to the
  most recent quoted prices of the top level in the limit order book: buy (sell) orders trade at the best
  available ask (bid) price." This is exchange trades signed by the quote rule.
- **Signed volume, eq. (3):** SV = number of buy contracts minus number of sell contracts.
- **Relative signed volume, eq. (6):** RSV = SV / (buys + sells), bounded in [-1, 1].
  RSV_close = RSV over 15:15-16:15 ET, the last hour before the CME maintenance break.
  Close-to-close mean RSV -2.4%; the standard deviation of RSV_close is about 6.55%.
- **Conditioning, section III.D:**
  - Figure 10 sorts all days into groups of about equal size by RSV_close.
  - Negative RSV_close is followed by significant positive returns in 2:00-3:00. Near-zero RSV_close
    gives returns that are "economically small and statistically indistinguishable from zero".
    Positive RSV_close gives a much weaker reversal (an asymmetry).
  - Table IV double-sorts on RSV_close terciles and the VIX at 16:15.
- **Regressions, eqs. (7)-(8):** hourly return on lagged RSV_close. A 1 SD decrease in RSV_close gives
  about +1.15 bp in 2:00-3:00. With a VIX interaction, the response is about 2.6 bp at VIX 20, 6.1 bp at
  VIX 30, and close to zero at VIX 12. The effect moves by one hour with the US/EU daylight-saving
  difference (eq. 9), which supports the European-open mechanism.
- **Trading strategies (section V, eqs. 10-11, Table IX), 2004-2020:**
  - Gross: OD (long 2:00-3:00) Sharpe 1.1. OD+ (1:30-3:30) Sharpe 1.3. BtD (OD+ only after
    RSV_close < 0, about 50% of days) Sharpe 1.8.
  - **After bid-ask costs: OD Sharpe -0.5 ("not profitable in practice"); BtD Sharpe 1.1.**
  - Costs are the ES bid-ask (buy at ask, sell at bid). ES overnight spread is one tick (0.25 points),
    about 0.5 bp.
- **Mechanism:** dealer inventory risk (Grossman-Miller type). Liquidity providers absorb the closing sell
  imbalance and carry it overnight. When European participants arrive, they unload it, and the price
  reverts upward.

## 2. The 2026 follow-up

Source: Boyarchenko, Larsen & Whelan, "The Disappearing Overnight Drift", Liberty Street Economics,
July 1, 2026 (https://libertystreeteconomics.newyorkfed.org/2026/07/the-disappearing-overnight-drift/).
It is a blog post: charts with captions, but few numbers.

- **Sample:** ES futures, January 2021 to December 2025, 1,245 trading days (original: 1998-2020,
  5,691 days). NQ and YM "show the same pattern".
- **Unconditional:** the 2:00-3:00 window, "previously responsible for more than 60 percent of the
  contract's 5.9 percent annualized close-to-close return — is flat". It "has averaged close to zero
  since 2021". No t-statistic is given.
- **Conditional:**
  - Days are sorted into four bins by end-of-day signed volume. In 2007-20, large negative closing
    imbalances are followed by positive overnight returns.
  - In 2021-25, "the spread is much narrower, consistent with a weaker predictive link". The section is
    headed "The Order-Imbalance–Overnight-Return Relationship Has Broken Down".
  - No conditional coefficients are given for 2021-25.
- **Their explanation:**
  - The dispersion of closing imbalance has collapsed: the rolling SD of RSV_close fell from 6.5% to 2.9%.
  - Closing limit orders have become smaller, which they attribute to algorithmic slicing.
  - The VIX is about unchanged (mean 20.4 vs 19.4).
  - Their stated falsifiable prediction: the drift returns if imbalance dispersion widens again.
- **Implication for c34:** the mechanism says the extreme negative imbalance days still carry the
  premium; there are just fewer of them. That is the research question. But the post's own binned chart
  already shows the conditional spread narrowing in 2021-25. So the prior is low before any test.

## 3. Vendor data measurement feasibility — RESULT: NOT REPRODUCIBLE

What the paper needs: exchange **trades** signed buy or sell (aggressor side), counted in contracts,
for 15:15-16:15 ET.

What we have:

| Item | Finding |
|---|---|
| Source | Dukascopy-style CFD quote feed (`src/v17/data/dukascopy_csv.py`, `c6_pipeline.py`). US500 and US30 in `data/bars_m1_paired/`; US100 in `data/parquet/.../1m/`. |
| Fields | `bid_volume`, `ask_volume` (paired files); a single `volume` (US100 mid files). |
| Semantics | Volume of the vendor's **quote** stream on each side. It is not exchange trades. The CFD is an OTC quote from a market maker, not the ES order book. No trade prints, no trade prices, no aggressor flags. |
| Precision | The loader casts float volumes to **int64** (`c6_pipeline.py` lines 68-70). US500 15:15-16:15 ET, 2022 (14,997 minutes): every value is 0 or 1, the median is 0, and bid = ask volume in 97.8% of minutes. The information is gone even as a quote-activity measure. |
| US100 | One unsigned `volume` column: no side information at all. |
| Buyer vs seller initiated | **Cannot be distinguished** from any field. |
| Timestamps / session | UTC M1 bars, convertible to ET; the 15:15-16:15 window exists in the data. This is the only part that matches. |
| Versus paper | The paper's RSV uses exchange trade counts signed by the quote rule. Our fields are neither trades nor signed. |

Conclusion: **RSV_close cannot be reproduced from v17 data.** Following the owner's instruction, the
cycle stops here, before any proxy is proposed.

## 4-7. Hypothesis, entry/exit, stop, tests — drafted, not active

These apply only if section 3 is resolved by an approved data source (option A below). They are written
now so the decision is cheap. Nothing here is approved.

- **Hypothesis H1c:** on days in the most negative tercile of RSV_close, the ES/US500 mid return over
  2:00-3:00 ET the next morning is positive and exceeds the cost of a US500 CFD round trip. The neutral
  and positive terciles are not.
- **Entry:** long US500 (and, separately, US100) CFD at the ask at the 02:00:00 ET M1 bar open, on days
  where RSV_close (15:15-16:15 ET of the previous US session) is in the bottom tercile. Tercile cut-offs
  come from a trailing 252-day window only, so there is no lookahead.
- **Exit:** at the bid at the 03:00:00 ET bar open (the window end). No targets, no ladder.
- **Protective stop:** a catastrophic stop only, placed at 3 x the trailing 60-day standard deviation of
  the 2:00-3:00 return below entry. It exists to cap tail loss for FTMO's daily loss rule. If it moves the
  window result, that is reported, but it is not a tuned parameter. The owner must approve the multiple.
- **Comparisons (owner list A-G):**
  - A: all days;
  - B, C, D: bottom, middle and top tercile;
  - E: long-only random 60-minute windows in 18:00-09:30 ET, 10,000 draws;
  - F: US500 and US100 separately;
  - G: before 2021 and 2021+ separately.
- **Tests:**
  - mean return B minus C with a block bootstrap (block = 5 days);
  - mean return of B against window E;
  - all with FTMO costs (US500 0.6 point spread + 0.3 slippage per side; spread stress x1.5 and x2) and
    the existing gates.
  - 2024+ is reported as previously exposed data, not a holdout.
- **Sample limit:** overnight CFD prices are valid only from 2018-04-12. The tercile signal gives about
  80 trades a year: about 450 in 2018-04 to 2023 and about 230 in 2024-2026.

## 8. Known limitations (beyond section 3)

1. Our cost per round trip on US500 is about 1.2 points (about 2.5 bp at 4,800). The paper's ES cost was
   about 0.5 bp. Their gross BtD return per trade, a few bp, is near our cost before any decay.
2. The 2026 post reports the effect fading in exactly the period where our clean CFD data lives
   (2018+, with most of it 2021+).
3. A CFD is not ES. Basis, roll and quote differences overnight are unmodelled.

## 9. Pre-registration requirements (before any run)

- The owner chooses a resolution for section 3 (below), then approves sections 4-7 with the stop
  multiple, the tercile window and the costs.
- Commit the spec, then the conventions, then build: unit tests, an independent re-implementation, a
  hand check.

## Decision needed from the owner

A. **Buy real ES data with aggressor-side trades** for at least 2018-2026, from a CME-sourced vendor whose
   trade records carry the aggressor side. This is the only way to reproduce RSV. Cost and licence must be
   checked by the owner. No purchase is made without approval.
B. **A price-based proxy**, such as a negative 15:15-16:15 return. That is a different hypothesis. It is
   close to "buy after a sell-off", which is near the closed reversal families. It needs its own written
   hypothesis and approval, and I advise against it.
C. **Stop cycle 34.** The variable cannot be measured, and the 2026 follow-up says the effect has weakened.
