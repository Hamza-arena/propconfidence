# PropConfidence — a property valuation model that says how much it trusts itself

Hi, I am **Hamza Abubaker**, an AI/Python student in Lahore, Pakistan. I am
still learning. This is a learning project, built step by step and tested
adversarially: one pass tried to prove the model wrong, the next fixed what
was proven.

PropConfidence estimates a house price for **8 Lahore societies** and, more
importantly, returns a **measured confidence band** with every estimate:

- DHA, Bahria Town, Johar Town, Gulberg, Model Town, Cantt, Wapda Town,
  Allama Iqbal Town
- Output: 2018–19 base estimate, **2026 calibrated estimate**, 80% and 90%
  bands, a confidence label, the calibration factor range, and the basis
  label — or an honest **withhold** when the input is outside what the model
  knows (unsupported society, plots, extreme area/rooms, unknown unit).

## Measured results (grouped holdout, test n = 1,490)

| Metric | Result |
|---|---|
| Median absolute percentage error (MdAPE) | **16.0%** |
| 80% band coverage (actual prices inside) | **82.4%** |
| 90% band coverage | **92.7%** |
| Bias | +2.6% |

Per society, error ranges from about 11.4% (Wapda Town) to about 21%
(Gulberg). Full per-society numbers: `reports/EIGHT-SOCIETIES-2026.md`.

## How it works

1. **Data** — 6,298 cleaned 2018–19 asking-price listings for the 8
   societies (CC0 source, see `DATA-SOURCES.md`), plus later snapshots used
   only to calibrate the time factor, and FBR official valuation tables as a
   cross-check.
2. **Model** — quantile gradient boosting on log price-per-marla, with
   society × property-type and society × area-band features.
3. **Confidence** — conformal prediction bands, calibrated per society
   (Mondrian), so the band promise is measured on held-out data, not guessed.
4. **2026 calibration** — society-specific factors (roughly ×1.7–×2.2) from
   snapshot ratios with damped CPI growth, leakage-corrected after an
   adversarial round found overlap between snapshot and base data.
5. **Adversarial testing** — three attacker rounds found, among other
   things: DHA phase heterogeneity, flat-vs-house factor differences,
   name-variant traps (DHA Rahbar, Model Town Extension), area-unit traps
   (kanal vs marla), and calibration leakage. Proven issues were fixed and
   re-validated; reports are in `reports/`.

## Example

```python
from propconfidence.model import PropConfidence8Societies2026

model = PropConfidence8Societies2026.load()
result = model.predict({
    "locality": "DHA Phase 6",
    "property_type": "House",
    "area_marla": 10,
    "bedrooms": 5,
    "bathrooms": 5,
})
# 2026 estimate about PKR 7.34 crore, with a wide honest band,
# confidence label, factor range and basis label.
# Unsupported society / plot / extreme input -> estimate withheld, with reason.
```

Train the artifact first (model files are not shipped in this repo):

```bash
pip install -r requirements.txt
PYTHONPATH=src python -m propconfidence.cli train
PYTHONPATH=src python -m pytest tests/ -q
```

## Limitations — please read before using any number

- This is **not** a perfect or "best" model, and it does not give exact or
  market prices. It gives an estimate with a measured error range.
- Base data is **2018–19 asking prices**, not sold prices, and not current.
  The 2026 figure is **calibrated, not measured** — it has never been tested
  against dated 2026 transactions.
- Asking prices differ from closing prices; no closing discount is modelled.
- The model cannot see phase/street within a society, corner plots,
  condition, or renovation — the biggest price-setters. Bands are wide
  (median 90% band about 2.26× from low to high) because of this.
- **Plots are excluded.** Flats are weaker than houses and carry a low
  confidence cap.
- Headline error is measured on held-out listings from the same era and is
  flattered by re-listing density; error on a truly new current listing is
  likely higher (roughly 17–19%).
- Do not use this for buying, selling, lending, or investment decisions.

## What I learned

- A confidence band you have measured is worth more than a single number
  you have not.
- Adversarial validation finds real bugs: calibration leakage alone moved
  the DHA 2026 estimate by about 9%.
- Data freshness is the ceiling. The next step is dated, verified current
  listings — not a fancier model.

## Repository layout

- `src/propconfidence/` — model, core training/conformal code, CLI, guards
- `scripts/build_8societies.py` — rebuild the 8-societies dataset/model
- `data/clean/` — cleaned CC0-derived base data + quarantine with reasons
- `data/reference/` — Lahore societies reference table
- `reports/` — validation, adversarial loops, market-readiness assessment
- `DATASET-REQUIREMENTS.md`, `DATA-SOURCES.md` — requirements and every
  source, with licence status. Raw downloads and licence-unclear /
  approval-needed data are **not** redistributed in this repo.

## Licence

Code: MIT (see `LICENSE`). Data: the included cleaned base data derives
from a CC0 source; other sources keep their own licences as documented in
`DATA-SOURCES.md` and are not included here.
