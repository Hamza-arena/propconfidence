# PropConfidence 8-Societies 2026 — Adversarial Loop 1

Backend/local only. No website/push/PC change.

**Execution blocker (plain words):** reading `src/propconfidence/model.py`
triggered an execution-risk notice, so that package code was NOT imported,
run, edited, or tested in this loop, and the saved pickle was not loaded.
Attack/fix numbers below come from (a) the published
`reports/eight_societies_2026.json`, (b) independent replication on the
clean CSVs with a grouped holdout (train 3,642 / calibration 979 / test
1,677; group overlap 0 — same protocol family, different split seed, so
replication numbers differ slightly from published), and (c) raw snapshot
files. Wiring fixes into the live predict API needs Hamza's approval to
run/edit that package code. A standalone fix module + tests were added:
`src/propconfidence/adversarial_fix.py`, `tests/test_adversarial_fix.py`
(4/4 pass, run manually — pytest not in venv).

## Phase A — Attacker: proven / not proven

| # | Attack | Result (numbers) | Severity | Proven? |
|---|---|---|---|---|
| A1 | DHA phase heterogeneity | Graana DHA house median ppm by phase: Phase 1 PKR 3.30m → Phase 7 6.29m (1.9×); Phase 6 alone 1,874 of ~2,900 phase rows, so pooled DHA calibration is Phase-6-dominated. Base data has no phase field at all. DHA MdAPE 19.24% published / 20.78% replication, PPE20 47–52%. | High | ✅ |
| A2 | Gulberg snapshot conflict | Talha ratio 1.817 vs Graana 1.477. Composition: Graana Gulberg houses median area 12 marla (63/109 in 7–12 band), Talha median 20 (40/64 in 12–25), base median 20. Narrower bands: Talha 1.728, Graana 1.458 — conflict survives banding, so composition explains part, not all. | High | ✅ |
| A3 | Model Town cov80 below promise | Published 70.7% (n=58); replication baseline 74.4% (n=82). | Medium | ✅ |
| A4 | Per-society coverage | Published cov80 below 80 in 5/8 societies (Model 70.7, Gulberg 75.4, Iqbal 77.8, Cantt 78.5, DHA 79.6) while overall 80.9 hides it. Replication same pattern. | High | ✅ |
| A5 | Flat vs house | Published Flat MdAPE 21.67%, cov80 71.0%, cov90 83.9% (n=93) vs House 15.91/81.5/90.6. Flat calibration ratio also differs: DHA flat 2.27–2.39 vs house 1.78–1.94; Gulberg flat 2.62 vs house 1.48–1.82 — house factor applied to flats is wrong. | High | ✅ |
| A6 | Extreme areas | ≤3 marla cov80 71.7%, 25–60 marla MdAPE 21.7% cov80 72.1%, >60 marla n=11 test only. No input guard in published API description. | Medium | ✅ |
| A7 | Missing rooms | 21.3% of base (Gulberg 29.8%, Iqbal 30.8%). Replication: missing MdAPE 15.10% vs present 15.98% — no accuracy harm, cov80 slightly lower (76.8 vs 80.5). | Low | ⚠️ partial |
| A8 | Unsupported society/type | Society withhold documented ✅. But Plot has 0 training rows and no documented type guard (prior ATTACKER-ROUND1 code reading); live test blocked. | Medium | ⚠️ code-reading only |
| A9 | Duplicate leakage | Exact group overlap 0 ✅. But soc/type/area/price keys overlap train↔test 679 keys (rooms differ) — near-duplicate relistings can cross splits and flatter MdAPE; magnitude unmeasured. Identical-feature groups ≥5: 284 groups, median max/min price 1.76× — irreducible spread or missing phase/condition. | Medium | ⚠️ door open |
| A10 | Calibration sensitivity | Narrow bands move ratios ≤0.09 except Gulberg; all-type vs house moves Model Town Graana 2.208→2.650, Bahria 2.210→1.946. Factor is method-sensitive ±10–20% for some societies. | Medium | ✅ |
| A11 | Rent/sale mixing | Base min price PKR 1.2m flat / 2.7m house, snapshots min 2.2–2.7m; 83 base rows <3m need eyeball but no rent-level (≤50k) rows in 8-society clean. Rent backtest already separated. | Low | ❌ not proven here |
| A12 | Snapshot date uncertainty | If Graana is 2023 not 2025, damped growth to 2026 is 1.129 vs 1.030 — factor shifts ~+9.6%. Talha 2024 vs 2023 shifts ~7%. Uncertainty range partly covers, central does not. | Medium | ✅ |

## Phase B — Fixer (replication, same grouped protocol)

Fixes tried: society×type and society×area-band median-ppm features,
society×area interactions, price/marla target, Mondrian (per-society,
flat-aware) conformal with shrinkage to global, plus standalone
validation/widening module (Plot/unsupported withhold, area 1–100,
rooms 0–15, Flat/Gulberg/Model Town confidence caps + band widening
×1.20/×1.15/×1.10, extreme-area low cap).

Before (replication baseline) → after (best fix, ppm target):
- Overall MdAPE 15.82 → **15.64**, PPE20 59.5 → 60.3, cov80 79.8 → **81.9**, cov90 92.6 → 92.5
- Per society MdAPE: Bahria 11.05→10.98, Johar 13.43→12.98, Gulberg 17.76→16.90, Model 16.29→15.22, Cantt 14.41→14.50, Iqbal 13.40→14.78 (worse), Wapda 12.30→13.89 (worse), DHA 20.78→20.75 (flat — phase data missing, feature fixes cannot cure)
- Cov80 after: Cantt 87.2, Bahria 87.1, Iqbal 84.5, DHA 81.7, Johar 78.0, Wapda 78.8, Model 79.3, **Gulberg 73.3 still below promise**; Flat cov80 69.1→71.6 still below.
- Honest trade-off: overall/coverage improved, Iqbal/Wapda MdAPE got worse; DHA unchanged. First fix attempt (price target) was worse overall (15.96) and was rejected.

Not fixed in code (blocker above): wiring validation/widening into live
predict, retraining shipped artifact, flat-specific 2026 factor,
phase feature (needs phase-labelled training data — Graana has it,
base does not).

## Phase C — Attacker round 2 (remaining proven weaknesses)

1. **DHA still ~20.8% MdAPE, PPE20 47.6%** — phase/condition data absent; no feature trick fixes it. Needs phase-labelled verified listings.
2. **Gulberg cov80 73.3%, cov90 81.4%** after fix — band still breaks promise; widening module helps directionally but unvalidated live. Snapshot conflict unresolved.
3. **Flat cov80 71.6%** — flats need own model/factor or withhold; n=343 total is thin.
4. **25–60 marla MdAPE ~21%, cov80 75.3%**; ≤3 marla cov80 75.8% — extremes remain weak, now flagged low.
5. **Calibration central factor ±10% method/date sensitivity** (A10/A12) — only verified current listings replace this.
6. **Near-duplicate leakage magnitude unknown** (679 overlapping keys) — stricter dedup sensitivity run still owed.
7. Published artifact still pre-fix until package code is cleared to run/edit and retrain.

## Next loop targets
Phase-labelled DHA data from Graana (licence/origin check first),
flat-specific model+factor, Gulberg verified listings, stricter-dedup
sensitivity, then re-attack. Validation was not weakened; segment
losses are reported alongside gains.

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
