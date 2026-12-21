# PropConfidence — Dataset Requirements (Rightmove-style, Pakistan-adapted)

Visible name: **PropConfidence** (PropAgent Confidence Model, short: PA-Confidence).
Purpose: one portable backend model that returns a price estimate **plus a
measured confidence band**, liftable into any other project with minimal
performance/problem impact.

## 1. The Rightmove lesson we copy, and what we cannot

Rightmove's strength is data, not algorithm: Land Registry **sold prices**
since 1995, surveyor data, own listing history, search demand; monthly
recalibration; hold-out testing; range + confidence; no estimate when data
is too thin.

Pakistan has no public sold-price registry and no official house price index.
Therefore PropConfidence requirements are honest about the substitute:

| Rightmove requirement | PropConfidence (Pakistan) requirement |
|---|---|
| Sold price (ground truth) | Asking price labelled as asking; closing price only from first-party verified deals/survey, never invented |
| Every address since 1995 | Society/locality coverage map with counts; thin localities flagged, band widened or estimate withheld |
| Monthly refresh | Freshness date on every row; data older than 45 days flagged stale for live use; monthly recalibration once feed exists |
| Listing history + search demand | First-party listings feed (agent_ref idempotent), enquiry/save counts when portal supplies them |
| Confidence range | Measured band (conformalized quantile), coverage tested on grouped holdout, by locality density |
| No estimate on thin data | `confidence: low / withhold` state in API, never a fake precise number |

## 2. Required fields (schema v1)

Required: `property_id, city, locality (society/area), property_type,
purpose (sale|rent), price_pkr, area_marla, bedrooms, bathrooms,
date_added, source, licence`
Optional: `latitude, longitude, phase/block, condition, age_years,
furnishing, agent_ref, verified (bool), closing_price_pkr, days_on_market`

Rules: 1 marla = 225 sqft (Lahore convention, recorded in config);
price > 0; area 0.5–500 marla for houses/flats (farm houses separate);
bedrooms/bathrooms 0–30 (0 = unknown, flagged, not treated as real zero
in confidence); coordinates inside Pakistan bounding box or dropped.

## 3. Coverage requirement (wide society range)

- Minimum viable: one city, ≥50 societies/localities, ≥10,000 sale rows,
  top-20 localities each ≥100 rows.
- Target: Lahore ≥150 localities; then Karachi/Islamabad with same schema.
- Every locality in `data/reference/societies_lahore.csv` with row counts,
  median price/marla, density tier (dense ≥300, medium 80–299, thin <80).
- Thin localities: model may predict but confidence must say so.

## 4. Quality gates (cleaning pipeline must enforce)

1. Schema validation — missing required column = hard fail.
2. Society name normalization — case/space/punctuation + alias map
   (e.g. "DHA Defence" variants), unknown names kept but reported.
3. Exact + near-duplicate removal (locality|type|area|bed|bath|price±1%).
4. Outlier quarantine (not silent delete): price/marla outside p0.5–p99.5
   by property type, impossible rooms/area — written to quarantine file
   with reason.
5. Missing rooms flagged `missing_rooms_data`, kept for training with
   indicator, counted in confidence.
6. Idempotent: running cleaning twice gives identical outputs + report.

## 5. Licensing & sourcing rules

- Only openly licensed data (CC0/CC-BY/Apache) or first-party data with
  consent (agent/owner submitted, verified).
- No scraping sites whose terms forbid it (Zameen etc. live scraping: no).
- Licence-unclear data: research/benchmark only, clearly labelled, never
  in the shipped training set.
- Every file in `data/raw/` listed in `DATA-SOURCES.md` with source,
  licence, date taken, rows, and what it is used for.

## 6. Validation requirement

Grouped holdout (near-duplicates never split across train/test),
calibration split separate from test. Report MdAPE, PPE10, PPE20, bias,
and 80%/90% band coverage overall + by density tier + top localities.
A band that does not cover at its promised rate is a failed model,
however good the point estimate looks.
