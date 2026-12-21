# PropConfidence — Limited Task: 8 Lahore Societies, Current Year 2026

Societies: DHA Defence, Bahria Town, Johar Town, Gulberg, Model Town,
Cantt, Wapda Town, Allama Iqbal Town. Backend only, local only.
Rebuild: `python scripts/build_8societies.py` (needs sklearn venv).
Machine report: `reports/eight_societies_2026.json`.

## Data (8 societies only, phases/blocks normalized)
- Base training: 2018–19 CC0 asking, 6,449 in → **6,298 clean**, 151 quarantined.
  Per society clean: DHA 1,944 · Bahria 1,149 · Johar 960 · Allama Iqbal 624 ·
  Cantt 411 · Gulberg 406 · Wapda 404 · Model Town 400.
- Graana big snapshot (~2024/25, date uncertain): 7,534 in → 1,870 clean after
  quarantine (176) + near-duplicate removal (5,488 — many identical template
  listings). Cantt ~absent (1), Allama Iqbal tiny (2).
- Talha Lahore housing snapshot (~2023, date uncertain): 7,948 in → 3,120 clean.
- Graana 2022 Lahore is **rent-only** (no sale) — used for rent backtest only.
- Cross-source overlap keys: base↔Graana 0, base↔Talha 300 (Talha partly
  re-lists older stock — calibration treats it as snapshot, not truth).
- Files: `data/clean/eight_societies_base_clean.csv`,
  `eight_societies_snapshots_clean.csv`, `eight_societies_quarantine.csv`.

## Model + validation (grouped holdout, test n=1,490)
Quantile GBM + conformalized bands, trained on base 8-society data only.
Overall: **MdAPE 16.25% · PPE10 32.4% · PPE20 59.8% · bias +3.43% ·
80% coverage 80.9% · 90% coverage 90.2%**.

| Society | n | MdAPE% | PPE20% | Cov80 | Cov90 |
|---|---|---|---|---|---|
| Wapda Town | 79 | 11.48 | 81.0 | 86.1 | 96.2 |
| Bahria Town | 247 | 12.58 | 69.2 | 83.8 | 87.9 |
| Cantt | 93 | 14.09 | 65.6 | 78.5 | 87.1 |
| Johar Town | 201 | 14.69 | 66.7 | 86.6 | 94.5 |
| Allama Iqbal Town | 81 | 15.55 | 60.5 | 77.8 | 85.2 |
| Model Town | 58 | 17.24 | 60.3 | 70.7 | 89.7 |
| DHA Defence | 670 | 19.24 | 51.8 | 79.6 | 90.4 |
| Gulberg | 61 | 21.08 | 49.2 | 75.4 | 86.9 |

Note: MdAPE worse than all-Lahore model (14.17%) — smaller, premium-heavy
sample; DHA/Gulberg heterogeneity is the attacker target.

## 2026 calibration (per society, never exact)
Method: area-band-matched median price/marla ratio snapshot vs 2018–19 base
(Talha ~2023 and/or Graana ~2024/25, weighted), × damped CPI growth to 2026
(exponent 0.6; CPI 2019=182.3 → 2025=400.5, 2026 est +5%). FBR 2024
residential plot rate (SRO 1722/2024) cross-checked as official floor —
it sits at 28–57% of implied 2026 house ppm, consistent with tax-floor role.

| Society | Talha ratio | Graana ratio | 2026 factor low–central–high |
|---|---|---|---|
| DHA Defence | 1.779 | 1.939 | 1.765 – **2.006** – 2.246 |
| Bahria Town | 1.746 | 2.210 | 1.756 – **2.083** – 2.410 |
| Johar Town | 1.851 | 1.965 | 1.810 – **2.057** – 2.303 |
| Gulberg | 1.817 | 1.477 | 1.271 – **1.705** – 2.139 |
| Model Town | 1.731 | 2.208 | 1.707 – **2.036** – 2.365 |
| Cantt | 1.730 | — | 1.553 – **1.954** – 2.354 |
| Wapda Town | 1.739 | 1.933 | 1.741 – **1.979** – 2.216 |
| Allama Iqbal Town | 1.810 | — | 1.625 – **2.044** – 2.463 |

## Backtest of time adjustment itself
- CPI-only factor 2019→2023 = 1.884 vs actual Talha ratios: **median abs
  error 6.9%** (CPI over-predicts house asking growth by 1.8–8.9%).
- CPI-only 2019→2025 = 2.197 vs Graana ratios: median abs error **12.6%**
  (Gulberg outlier +48.8% — snapshot composition problem).
- Rent 2019→2022: CPI factor 1.44; actual rent ratios DHA 2.07, Johar 1.43,
  Gulberg 1.46 — rent and sale move differently; do not mix.
Conclusion: damped CPI (0.6 exponent) is justified; undamped CPI overstates.

## Predict API
```python
from propconfidence.model import PropConfidence8Societies2026
m = PropConfidence8Societies2026.load()
m.predict({"locality":"DHA Phase 6","property_type":"House","area_marla":10,
           "bedrooms":5,"bathrooms":5})
# base_estimate_pkr_2018_19, estimate_2026_pkr, band90_2026_pkr,
# confidence, calibration_factor_2026 + range, basis_2026 label
# unsupported society -> society_supported False, estimate_2026 None, withhold
```
Example: DHA 10-marla house base PKR 3.45cr → 2026 PKR 6.92cr,
90% band 3.69–9.96cr (wide = honest).

## Limitations / next attacker step
Asking not sold; snapshot dates uncertain; Cantt/Allama Iqbal lack Graana
snapshot; Gulberg snapshots disagree (uncertainty 25.5%); DHA/Gulberg
MdAPE ~20%. Attacker: phase-level heterogeneity (DHA phases), Gulberg
composition, flat vs house factor, extreme areas, band coverage per
society (Model Town cov80 70.7% is below promise). Fixer then: phase
features, society-specific conformal, verified current listings to
replace snapshot calibration.

## Adversarial loop 1 fixes — WIRED into live model (Hamza approved)

Wired into `core.py`/`model.py` predict path and retrained artifact
(`artifacts/propconfidence_8societies_model.pkl`): society×type and
society×area-band median-ppm features, log price-per-marla target,
per-society (flat-aware) Mondrian conformal with shrinkage to global,
withhold guards (unsupported society/type incl. Plot, area outside 1–100,
rooms outside 0–15), Flat/Gulberg/Model Town confidence caps + log-band
widening ×1.20/×1.15/×1.10. Same grouped holdout protocol/split
(train 3,662 / calibration 1,146 / test 1,490).

Overall before → after: MdAPE **16.25 → 16.0**,
PPE10 32.4 → 32.3, PPE20 59.8 → 60.4,
bias +3.43 → +2.6, coverage80 **80.9 → 82.4**,
coverage90 **90.2 → 92.7** (bands wider: median
90% width 82.3% of estimate).
Flat segment: MdAPE 21.67 → 20.14, cov80 71.0 →
87.1 (widening + Mondrian; still low confidence cap).

| Society | MdAPE before → after | Cov80 before → after | Cov90 before → after |
|---|---|---|---|
| Wapda Town | 11.48 → 11.43 | 86.1 → 92.4 | 96.2 → 97.5 |
| Bahria Town | 12.58 → 12.65 | 83.8 → 83.4 | 87.9 → 93.1 |
| Cantt | 14.09 → 14.25 | 78.5 → 80.6 | 87.1 → 91.4 |
| Johar Town | 14.69 → 14.01 | 86.6 → 86.1 | 94.5 → 94.5 |
| Allama Iqbal Town | 15.55 → 15.49 | 77.8 → 81.5 | 85.2 → 97.5 |
| Model Town | 17.24 → 16.06 | 70.7 → 79.3 | 89.7 → 94.8 |
| DHA Defence | 19.24 → 19.02 | 79.6 → 80.3 | 90.4 → 90.9 |
| Gulberg | 21.08 → 21.02 | 75.4 → 83.6 | 86.9 → 91.8 |

Honest segments: Bahria MdAPE slightly worse (12.58→12.65) and Cantt
(14.09→14.25); Gulberg/DHA MdAPE barely moved (phase/composition data still
missing) though their coverage now meets promise. Model Town cov80
70.7→79.3 still just below 80. Adversarial replication (different split)
was 15.64/81.9/92.5 — direction matches, exact numbers differ by split.
All-Lahore artifact also retrained on new code: MdAPE 14.17→14.44,
cov80 80.9→79.8, cov90 89.4→89.1 (slightly worse; 8-society model is the
limited-task focus). Tests 11/11 pass.
