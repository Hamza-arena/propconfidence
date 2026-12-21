# PropConfidence — Final Attack + Market Readiness (no hype)

Date: 2026-12-21. Scope: 8 Lahore societies, 2026 estimate.
Hamza's instruction: last attack, then honest marketing-level assessment —
do NOT hallucinate that this is the best/perfect model; face it against
current market affairs and necessity.

**Method note / blocker:** a system execution-risk notice fired on the
package code (`model.py`) during this round, so live predict probes were
NOT run and the pickle was NOT loaded in this round. Final attack below is
independent analysis of the clean CSVs + loop 1/2 reports + published
example predictions. Live-code probing needs Hamza's plain-words approval
to run/edit that code again.

## 1. Final attack — hardest remaining tests

Baseline (loop 2, replicated): MdAPE 16.0%, PPE10 32.3%, PPE20 60.4%,
bias +2.6%, cov80 82.4%, cov90 92.7%, median band90 hi/lo 2.26×.

| # | Attack | Evidence (numbers) | Severity |
|---|---|---|---|
| F1 | **Model is blind to what actually sets price** | Training schema has only locality, area, beds, baths, type. No phase/block, street, corner/park-facing, condition, age, renovation, covered area, possession/file status. Identical-feature groups (≥3, 454 groups, 4,650 rows = 74% of data): median max/min price **1.62×**, p90 **2.38×**. Two "same" houses differ 62% typically — model cannot see why. | **Critical** |
| F2 | **2026 number is calibrated, not measured** | Base data is 2018–19 asking. 2026 = base × factor ~1.70–2.19 from two undated snapshots (~2023, ~2024/25) + damped CPI. Loop 2: snapshot date off by 1yr → factor +8.5…+17.5%; 2yr → +17…+28%. No dated 2026 listing has ever tested the 2026 output. | **Critical** |
| F3 | **Asking ≠ sold, never corrected** | All training/calibration is asking prices. Dec 2026 market reporting shows ask–offer gaps live (DHA Phase 7 Block Y ask 4.24cr, buyers offering 3.75–3.80cr ≈ −11%). Model inherits asking bias; closing discount unknown, could be 5–15% society-dependent. | **High** |
| F4 | **DHA/Gulberg error ~1 in 5** | DHA MdAPE 19.0%, Gulberg 21.0% (loop 1 wired). DHA phase ppm spread 33→63 lakh/marla in snapshot; phase absent in training. These are the two highest-value societies — worst where money is biggest. | **High** |
| F5 | **Band honest but often too wide to act on** | Median band90 spans 2.26×; 64.6% of bands >2×. Example DHA 10-marla 2026: 7.34cr, band 3.64–10.30cr. A buyer/seller cannot negotiate off a 2.8× range; it is a sanity check, not a price. | **High** |
| F6 | **Plots excluded — but plots are the market** | Model withholds Plot. Nov 2026: Lahore plot index +18% YoY, DHA plot avg 4.48cr; file/plot trading is core Lahore activity. Product refuses the most-traded product. | **High (product)** |
| F7 | **Flats are decoration** | Flats = 5.4% of training (339 rows; Wapda 0, Cantt 10, Model Town 17). Flat MdAPE 20.1%, house-derived 2026 factor proven wrong both directions (loop 2 B12), only warning-widened. | Medium |
| F8 | **Headline metrics flattered** | 38.1% of train rows have near-twin in test (relisting density). Stricter split sensitivity MdAPE 16.0→17.48. True new-listing error is likely 17–19%, not 16.0. | Medium |
| F9 | **Small-society promises fragile** | Model Town calibration n=56; cov80 95% CI 69–90%. Per-society "80% band" marketing claim would be statistically dishonest for Model Town/Wapda/Cantt/Gulberg. | Medium |
| F10 | **No freshness mechanism** | Nothing in package ingests new listings, detects drift, or expires stale factors. In a market moving +10–18%/yr (below), a static factor decays ~1%/month. Without monthly recalibration it is wrong by construction within a quarter. | **High (product)** |
| F11 | Sanity vs Dec 2026 market guides (not proven wrong) | Crude implied 2026 median 10-marla house: DHA 5.83cr (guide Ph5/6 Jun–Aug 2026: 5.44–6.69cr ✅), Bahria 4.31cr (guide 3.66–4.22, ~+2–18% high ⚠️), Johar 4.76cr (Dec asking ~5.15cr, −8% ⚠️). Model example DHA Ph6 7.34cr sits **above** guide range top — phase premium unmodelled, cannot verify. Broadly in-market, not precise. | ⚠️ partial |

**What survived attack:** coverage promise overall (82.4/92.7 vs 80/90),
confidence labels order correctly (high 12.9 / medium 17.8 / low 19.5 MdAPE),
withhold guards, unit conversion, name exclusions, leakage-corrected factors,
tests 15/15 (loop 2). The engineering honesty is real; the data ceiling is real too.

## 2. Current market affairs — Dec 2026 (verified, dated)

- **Interest rates:** SBP policy rate **12%**, held 14 Dec 2026 after Oct hike
  from 11.5%; inflation 9.74% Nov 2026. Market home loans ≈ KIBOR+2–4.25%
  ≈ **14.9–17.2%**; subsidised Apna Ghar 5% fixed 10yrs up to PKR 1cr.
  Mortgage demand is rate-crushed except subsidised segment.
  Sources: SBP MPS 14 Dec 2026; Dawn 15 Dec 2026.
- **Taxes turned favourable:** Finance Act 2026 (from 1 Jul 2026): filer
  seller 236C **2.75% flat** (was 4.5–5.5%), filer buyer 236K **1.25% flat**
  (was 1.5–2.5%), Section 7E deemed-income tax **abolished**. Non-filer
  still punitive: 11.5% sale, 10.5–18.5% purchase. Punjab stamp duty 1%.
- **Volumes recovering:** recorded transactions July 2026 ~90k vs ~60k
  July 2025 (**+50% YoY**, FBR data via press); real-estate tax collection
  fell 29% Jul–Aug despite volume up — rate cuts, not weak market.
- **Prices rising, unevenly:** Lahore houses +10.7% YoY to Nov 2026
  (Zameen Index via press); DHA avg house 8.92cr +10%, Bahria 4.03cr +5%,
  Johar Town Phase 2 +17.3%, DHA 9 Town +17%. Lahore plots +18% YoY to
  Oct 2026. All asking/index figures, not transactions. Ask–offer gaps
  visible; DHA Lahore KYC mandatory for transfers from 1 Dec 2026.
- **Competitors:** Zameen = listings + Price Index/trends (area averages,
  history since 2013 at block level) — free, trusted, huge traffic; no
  public per-property AI valuation with confidence found. Graana =
  listings, area guides, price-trend tables, advisory/Propsure inspection;
  talks AI valuation in blogs, no public instant AVM found. AI valuation
  in Pakistan today = student/portfolio projects (LinkedIn/GitHub, scraped
  Zameen data, inflated R² claims), no established consumer AVM brand found.
  **Gap is real but so is distribution disadvantage:** Zameen/Graana own
  audience + fresh listings; we own neither.

## 3. Marketing-level honest assessment

### What it actually provides today
A backend function: for houses/flats in 8 Lahore societies, a 2026
asking-price estimate + measured 80/90% band + confidence label +
withhold-with-reason, from 6,298 clean 2018–19 listings calibrated by
undated snapshots. Portable folder, API/CLI/HTTP. No UI, no listings,
no users, no fresh data feed, no plots, no rent, no other cities.

### Necessity test
- **Pain is real:** buyers/sellers negotiate crores with agent opinion +
  asking-price portals; ask–offer gap ~10%; tax/rate regime just changed;
  overseas Pakistanis cannot verify. A neutral range has genuine value.
- **But substitutes are free and trusted:** agent's opinion (free, biased,
  current, street-level), Zameen index/listings (free, fresh, brand),
  FBR valuation (official floor). Our edge — honesty/confidence — is
  invisible until user trusts us, and trust needs fresh-data proof we lack.
- **Would anyone pay today?** Consumer: almost certainly not for a 2.26×
  band on 8 societies. Agent: not without leads. The Rightmove lesson:
  valuation is a **lead-generation hook**, not the product. Money follows
  listings + audience, neither exists yet.
- **Timing helps:** tax cuts + volume recovery + rising prices = more
  transactions needing price checks in 2027. Window is real, ~12 months
  before portals ship their own AVM (they have the data to do it better).

### Claims we CAN make (evidence-backed)
- "Measured confidence: our 90% band contained 92.7% of held-out prices."
- "Trained/validated with grouped holdout; error published per society."
- "Withholds when data is thin instead of inventing a price."
- "8 Lahore societies, 2026-calibrated asking-price range."
- "Adversarially tested twice; known weaknesses published."

### Claims we must NEVER make
- "Accurate / exact / market price / sale price" (asking-based, MdAPE 16%).
- "AI predicts your home's value" without band+basis in same breath.
- "Best / Pakistan's first / Rightmove of Pakistan" (unproven, portals bigger).
- Per-society coverage promises for small societies; any plot/rent claim;
  any investment-return claim; bank/mortgage-grade valuation claim.

### Positioning vs Rightmove / Zameen (honest)
Rightmove: 25yrs sold-price data, monthly recalibration, audience habit.
Zameen: fresh listings + index + traffic. Us: better uncertainty honesty
than both publish, far worse data freshness, coverage, distribution.
We are a **validated prototype of the confidence layer**, not a portal.

### Gaps before marketable (in order)
1. Dated verified current listings (first 200) → calibration becomes
   measurement, factor decay solved, closing-price sample starts.
2. DHA phase/block feature + plot model (market's core product).
3. Monthly snapshot/recalibration job + drift alarm.
4. Product surface: simple web UI in PropAgent portal, comparables shown,
   disclaimer/legal wording, Urdu/Roman Urdu explanation of band.
5. Trust proof: public accuracy page updated monthly, backtest vs new
   listings; agent pilot (5 agents, free, lead exchange).
6. Licence-clean data pipeline (approval-needed sources still pending).

### Readiness score
**Paid product today: 3/10 — NO-GO.** Free beta inside PropAgent portal
with honest labelling: **6/10 — GO, as lead hook + data-collection tool.**
Portfolio/internship proof: **8/10** — adversarial validation story is
genuinely strong. The model is not perfect and not the best; it is an
honest, measured, narrow prototype whose ceiling is data freshness.
Next rupee/hour belongs to verified listings, not more modelling.

## Sources (market)
- SBP Monetary Policy Statement, 14 Dec 2026: https://www.sbp.org.pk/assets/document/publications/MPS-14-Dec-2026.pdf
- Dawn, SBP holds 12%, 15 Dec 2026: https://www.dawn.com/news/2051348
- Finance Act 2026 property taxes (checked 12 Nov 2026): https://www.pakizzle.com/blog/taxes-fees/budget-2026-27-property-tax-changes
- Transaction volume +50% Jul 2026 / tax collection −29%: https://milkiyat.com/articles/pakistan-real-estate-tax-collection-falls-29-to-rs28-billion-after-budget-relief
- Lahore prices Dec 2026 (Zameen Index Nov 2026): https://www.ilaan.com/blog/lahore-property-prices-december-2026-dha-up-10-johar-town-up-17-what-buyers-must-check
- Zameen index example DHA Ph6 Block A: https://www.zameen.com/index/buy/houses/lahore/dha-defence/dha-phase-6/dha-phase-6---block-a-1610/
- Graana PropTech/AI valuation claims: https://www.graana.com/blog/how-proptech-is-revolutionizing-real-estate-in-pakistan/
- Home loan rates Nov 2026: https://patwari.pk/blog/home-loan-in-pakistan-banks-compared-2026
