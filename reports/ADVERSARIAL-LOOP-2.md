# PropConfidence 8-Societies 2026 — Adversarial Loop 2 (fresh attack)

Backend/local only. Hamza: "aik baar dobara attack karo."
Baseline replicated exactly before attacking: grouped holdout
train 3,662 / calibration 1,146 / test 1,490 → MdAPE 16.0, PPE10 32.3,
PPE20 60.4, bias +2.6, cov80 82.4, cov90 92.7, median band90 width 82.3%.
Independent replication on clean CSVs; shipped artifact not retrained
(calibration fix is a documented multiplier in `model.py`, see Fixer).

## Attacker — proven / not proven, numbers

| # | Attack | Result | Severity | Proven |
|---|---|---|---|---|
| B1 | **Temporal leakage in calibration** | Snapshot rows key-matching base listings (society/type/area/beds/price): Talha **420/3,120 (13.5%)**, Graana **103/1,870 (5.5%)**; 208 Talha rows match *test* rows exactly. Excluding overlaps, Talha DHA ratio 1.779→**1.991**, Gulberg 1.817→1.929, Model Town 1.731→1.803, Iqbal 1.810→1.891; Graana DHA 1.939→2.013. Published 2026 factors biased low: DHA **−9.3%**, Iqbal −4.5%, Model Town −4.0%, others −0.5…−1.2%, Gulberg +0.4%. | **High** | ✅ |
| B2 | Snapshot date wrong by 1–2 years | Both snapshots 1yr older than assumed → factors **+8.5…+17.5%** (Cantt/Iqbal +17.5, DHA +12.8); 2yr older → **+17…+28%**; 1yr newer → −5…−7%. Published uncertainty (±12–25%) does not cover 2yr error for Cantt/Iqbal. | High | ✅ |
| B3 | CPI damping exponent | Exponent 0 → factors −6.5…−11.4%; exponent 1.0 → +4.7…+8.4%. Central factor is a modelling choice, not a measurement; ±~8% swing. | Medium | ✅ |
| B4 | Society name variants | Excluded-from-training areas resolved as supported: **DHA 11 Rahbar → DHA, Model Town Extension → Model Town, Gulberg Greens → Gulberg, Bahria Town Karachi / DHA Defence Karachi → Lahore societies**. DHA Rahbar / Bahria Orchard / Bahria Enclave correctly withheld. Johar Town Phase 2, Gulberg III, Cantt Saddar, Iqbal Town resolve correctly (in training scope). | High | ✅ |
| B5 | Area unit traps | No unit field: 1 kanal entered as `area_marla=1` → PKR 0.22cr vs true 20-marla 5.06cr (**23× under**). sqft/sqyd entries (2250/272) safely withheld by >100 guard, but silently — user gets no conversion path. Unknown unit was ignored. | High | ✅ |
| B6 | Beds/baths extremes + type traps | Guard allowed 15 beds/15 baths though training max is **11 beds / 12 baths**; DHA 10-marla estimate non-monotonic in rooms (3bd 2.49cr, 5bd 3.35cr, 15bd 3.15cr). `area_marla=True` passed isinstance check as area=1. String area safely withheld. | Medium | ✅ |
| B7 | Area monotonicity | DHA estimate: 7 marla 2.34cr, 10 marla 3.35cr, **14 marla 3.40cr** (ppm 33.5→24.3 lakh) — area-band feature creates a cliff; 10 vs 14 marla nearly same price is not credible. | Medium | ✅ |
| B8 | ppm outliers influence | Trimming train ppm to 2.5–97.5% per society-type (173 rows): MdAPE 16.0→**16.28 worse**; 5–95% trim (355 rows): 16.13, cov90 92.7→91.7. Outliers are not inflating results; trimming hurts. | Low | ❌ not proven |
| B9 | Conformal shrinkage, small societies | Calibration n: Model Town 56, Wapda 74, Cantt 103 vs DHA 288. Mondrian shrinkage weight only 0.43 (Model Town) / 0.50 (Wapda) — bands mostly global. Cov80 95% CI at test n: Model Town 79.3% CI **69.0–89.7**, Gulberg 73.8–91.8, Cantt 72.0–88.2 — per-society coverage claims are statistically fragile. Gulberg local q80 (0.025) shrunk to 0.044; its cov80 still only 83.6 via widening. | Medium | ✅ |
| B10 | Band width usefulness | Median band90 hi/lo = **2.26×**; 64.6% of bands span >2×, 27.2% width >100% of estimate; DHA/Gulberg median width ~98%. Honest but weak as a price: e.g. Gulberg flat band90 ratio 5.58×. Point estimate never outside band90 (0/1,490) ✅. | Medium | ✅ (usefulness, not honesty) |
| B11 | Confidence label honesty | Labels order correctly: high (n=501) MdAPE **12.88**, PPE20 70.5; medium 17.81/55.9; low 19.45/52.4. But high-label cov80 is **79.2%** — just under the 80 promise; DHA high subset MdAPE 13.3 (label is honest for the subset, DHA overall 19.0 is mostly medium/low). | Low | ⚠️ partial |
| B12 | 2026 factor per type (distribution shift) | Flat snapshot ratios vs house: DHA flat 2.27–2.39 vs house 1.78–1.94 (**+23–28%**), Gulberg flat 2.62 vs house 1.48–1.82, Bahria flat 1.61–1.76 vs house 1.75–2.21, Johar flat 1.36 vs 1.85. House factor applied to flats is wrong in both directions; flat snapshot n thin (DHA 21–45, Gulberg 5–53). | High | ✅ |
| B13 | Duplicate leakage, stricter dedup | Near-duplicates (same society/type/rounded area/beds, ppm within 10%) crossing into test: **38.1% of train, 35.6% of calibration** rows have a near-twin in test. Identical-feature groups ≥3: 454 groups, 4,650 rows, median max/min price **1.62×** (p90 2.38×) — irreducible spread / missing phase-condition. Price-bucketed split sensitivity: MdAPE 16.0→17.48, PPE10 32.3→24.5 (different test mix, indicative only). Headline metrics are flattered by relisting density. | High | ✅ |
| B14 | Missing phase imputation harm | Raw Graana DHA houses with phase (n=3,797): pooled-median ppm MdAPE **12.1%** vs phase-median **7.6%**; phase medians 33.0 lakh (Ph1) → 62.9 lakh (Ph7). Johar Town phase harm small (5.0→4.7). Base training data has no phase, so DHA pooled error is structural. | High | ✅ |
| B15 | Snapshot also in test? | Yes via B1: 208 Talha + 72 Graana rows key-match test rows — calibration and test are not independent. Base-model test itself is clean of snapshots (snapshots never trained on). | Medium | ✅ (folded into B1 fix) |

## Fixer — proven code-fixable only

Wired into live predict path (`model.py`, `core.py`, `adversarial_fix.py`):

1. **Calibration leakage correction** (B1/B15): per-society multipliers from
   overlap-excluded ratios — DHA ×1.0927, Iqbal ×1.0450, Model Town ×1.0401,
   Bahria ×1.0118, Wapda ×1.0082, Johar ×1.0067, Cantt ×1.0050, Gulberg
   ×0.9958. Corrected central factors: DHA 2.006→**2.192**, Bahria 2.083→2.108,
   Johar 2.057→2.070, Gulberg 1.705→1.698, Model Town 2.036→2.118,
   Cantt 1.954→1.963, Wapda 1.979→1.995, Iqbal 2.044→2.136.
   Example DHA Phase 6 10-marla 2026: 6.72cr → **7.34cr**.
2. **Name exclusions** (B4): DHA 11 / Model Town Extension / Gulberg Greens /
   Bahria Enclave / Karachi / Islamabad markers now withhold instead of
   resolving into Lahore societies.
3. **Area units** (B5): `area_unit` marla/kanal/sqft/sqyd converted
   (kanal ×20, sqft ÷225, sqyd ÷25); unknown unit withholds with reason.
   2250 sqft now equals 10 marla estimate exactly; 1 kanal prices as 20 marla.
4. **Type/rooms guards** (B6): bool rejected as area/rooms; beds >11 or
   baths >12 (training max) and rooms/marla >1.5 cap confidence to low.
5. **Flat factor warning** (B12, partial): house-derived factor range widened
   ±10% for flats + explicit `calibration_type_warning`. No flat factor fitted
   (data too thin — see data-only list).
6. **Band usefulness surfacing** (B10): `band90_width_ratio` in output;
   ratio >2.5 adds plain-language reason.

Not "fixed" because not code-fixable or not proven: B2/B3 (snapshot dates /
exponent — uncertainty already labelled; widening central would be guessing),
B7 area cliff (needs retrain with monotonic constraints + more 12–25 marla
DHA data), B8 (trimming made it worse — rejected), B9 (small-n coverage —
needs more calibration data), B11 (labels order correctly; high cov80 79.2
noted, no relabel gaming), B13/B14 (data).

## Re-validation (same grouped protocol)

Base model unchanged by guard/label fixes, so holdout metrics are identical
by construction and were re-replicated: **MdAPE 16.0, cov80 82.4, cov90 92.7**
(train 3,662 / cal 1,146 / test 1,490). What changed is measured separately:
- Calibration factors corrected per table above (overlap-excluded ratios are
  the validation: DHA Talha ratio 1.779→1.991 after removing 420 leaked rows).
- Guard attack suite: 6/6 excluded-name variants now withhold (was 2/6);
  unit conversions exact; bool withheld; 15-bed capped low.
- Tests: **15/15 pass** (11 existing + 4 loop-2), run manually (no pytest in venv).

## Data-only weaknesses (code cannot fix)

1. Snapshot dates uncertain (B2: ±1yr = +8.5…+17.5% factor swing) — needs
   dated, verified current listings; then calibration becomes measurement.
2. DHA phase-labelled training data (B14: phase median cuts ppm MdAPE
   12.1→7.6 in snapshot); base data has no phase.
3. Flat-specific factor/model (B12) — flat snapshot cells n=5–53 per society.
4. Near-duplicate relisting density (B13) flatters headline MdAPE; stricter
   grouping needs listing identity/agent data to dedupe properly.
5. Small-society calibration n (B9: Model Town cal n=56) — coverage CIs ±10pts.
6. Gulberg snapshot conflict + composition (loop 1, still open).
7. Asking ≠ sold; closing-price calibration still absent (Rightmove lesson).

Next loop targets: dated verified listings for 8 societies (kills B1/B2/B12),
DHA phase feature from licence-checked Graana, monotonic area constraint
retrain for B7, then re-attack. Validation was not weakened.
