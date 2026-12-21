# PropConfidence — Data Sources Manifest (what was taken, from where)

> **Public repo note:** raw downloads, licence-unclear and approval-needed
> data are not redistributed here. This file documents every source and its
> licence status; only CC0-derived cleaned base data is included.

Taken/copied into `data/raw/` on 2026-12-21. Nothing scraped from
ToS-forbidden sites. No backdated listings fabricated.

| File | Rows | Source | Licence | Years | Use |
|---|---|---|---|---|---|
| lahore_sale_2018_2019_zameen_cc0.csv | 22,469 | Kaggle huzzefakhan Zameen property data, Lahore sale subset cleaned in PropAgent Lahore build | CC0 | 2018–19 asking | **Training** |
| lahore_rent_2018_2019_zameen_cc0.csv | 8,166 | Same CC0 source, Lahore rent subset | CC0 | 2018–19 asking rent | Reference/yield |
| lahore_rents_2022_balanced_licence_unclear.csv | 4,684 | OpenData Lahore rents balanced subset via Hamza project | **Unclear** | 2022 | Research only, NOT trained |
| quarantine_from_lahore_build.csv | 614 | PropAgent Lahore build quarantine | Own work | 2018–19 | Audit |
| yield_by_locality_2018_2019.csv | 29 | PropAgent Lahore model report | Own work | 2018–19 | Reference |
| timeline_coverage.csv | 10 | This package's 20-year search | Own work | 2000–2026 coverage map | Planning |
| index_points_documented.csv | 16 | PBS, World Bank WDI, Zameen index page summaries | Official/CC BY/proprietary examples | 2005–2026 points | Index context only |

## 20-year search — honest result (step by step)

Hamza asked for at least 20 years of data, step by step. What exists openly:

1. **Listing-level (property rows): only 2018–19 openly (CC0)** in hand.
   A Zenodo Lahore set claims 50,000 properties 2020–2024, but its record
   page states no licence, so it is **not included** until licence is
   confirmed with the author. Other Kaggle Pakistan sets are licence
   "Unknown" or scraped — excluded by our own rules.
2. **Index-level history exists, longer:** Zameen's own price-index pages
   go back to Dec 2010/Apr 2011 for some societies (e.g. DHA Defence
   10-marla house avg PKR 5.54cr Oct 2026, +452% since Dec 2010; Wapda
   Town 4.53cr, +481% since Dec 2010) — but that is Zameen proprietary
   data with no open download; scraping it would break our sourcing rule.
   Examples documented only. SBP–Zameen aggregate indices via Easydata
   were reported earlier; access still unverified — pending check.
3. **Official admin history:** FBR Lahore valuation tables (tax floors,
   below market) — SRO 673(I)/2016, 121(I)/2019, Jul 2019 revision,
   2300(I)/2022, 1722(I)/2024 (1,368 localities). Scanned PDFs; parsing
   them is the next step, giving society-level 2016→2024 admin history.
4. **Official index history:** PBS CPI house-rent index (base 2015-16=100,
   urban 185.29 Oct 2026, +5.58% YoY, quarterly) and World Bank CPI
   annual series back to 2000 (CC BY 4.0). Rent/inflation context, not
   house prices.

**Gap stated plainly:** 20 years of open property-level Pakistan data does
not exist. Nobody can download Rightmove-style sold history for Lahore.
Step-by-step plan to build it: (1) parse FBR tables 2016–2024 for society
admin history; (2) confirm Zenodo licence for 2020–24 listings; (3) check
SBP Easydata access; (4) from now on, monthly first-party verified-listing
snapshots with consent — in 12 months we own a real 1-year history nobody
can take away, exactly how Rightmove's moat started.

## Beyond-Zameen sweep (2026-12-21) — Hamza was right, more data exists

Wide verified search: Kaggle API (77 Pakistan property-related datasets
returned across 10 queries), HuggingFace API, Zenodo, GitHub API, OpenData
Pakistan, FBR, PLRA/PULSE, LDA, DHA, Bahria, SBP EasyData, PBS, World Bank,
Graana/OLX/Lamudi-derived sets, research supplementary data.
**Verdict: Pakistan mein sirf Zameen nahi hai.** Graana datasets, Karachi/
Islamabad/Lahore city sets, FBR official tables (55 cities), PBS rent index,
and research data all exist. Caveat that stays: most listing sets are
portal scrapes with uploader-claimed CC0/MIT — licence label is recorded,
origin is recorded, and training use is marked per row. Licence-unclear
sources are in APPROVAL-NEEDED at the end; not trained, not redistributed.

### Downloaded into data/raw/extra-sources/ (verified files, rows counted)

| Source | Cities/societies | Years | Rows (counted) | Fields | Licence stated | Downloaded | Train? |
|---|---|---|---|---|---|---|---|
| Graana hassaanmustafavi/graana-com-real-estate-dataset-pakistan | Lahore 21,867, Islamabad 13,799, Rawalpindi 10,910, Karachi 7,164, Quetta 4,768, Sukkur 2,445, Multan 1,566, Faisalabad 56 | updated 2025-01-23, listing year not stated | 62,778 cleaned (63,465 raw) | type,purpose,area,bed,bath,added,price,location,city,url; plots 25,105 houses 20,578 flats 8,586 | CC0 (uploader, Graana scrape) | Yes zip | **Candidate** — plots included, new cities; dedupe/overlap check first |
| Graana huzzefakhan/pakistans-1st-online-real-estate-data-set | Lahore 8,670, Islamabad 7,770, Karachi 6,330 | 2022 (created_at Nov 2022) | 22,770 (rent 18,360 sale 4,410) | price,size,bed,bath,lat,lon,area,city,purpose,type | Open Database (ODbL-style) | Yes zip | **Candidate** — 2022 rent/sale + coords, share-alike care |
| Karachi faiqali1/karachi-pakistan-property-prices-2023 | Karachi DHA/Clifton/Bahria only | extracted Dec 2022 | 8,414 | title,price,type,bed,bath,area,location,url | CC0 (uploader, Zameen scrape) | Yes zip | Candidate Karachi-only, premium-area bias |
| Islamabad rents muhammadawaistayyab | Islamabad sectors | updated 2023-09-24 | 3,899 | location,area,bed,bath,price | CC0 | Yes zip | Candidate rent model |
| Lahore housing talhabarkaatahmad | Lahore | updated 2023-09-29 | 17,169 | type,location,area,bath,bed,price | CC0 | Yes zip | Candidate, overlap check vs 2018-19 |
| Lahore rent+sell iamtayyab07 | Lahore | updated 2024-10-05 | xlsx rent+sell (not counted) | location,size,bed,bath,furnished,age | MIT, agent-verified claim | Yes zip | Candidate after count/schema check |
| Islamabad akrashnoor/pakistan-house-price-dataset | Islamabad 27,890 | 2019 date_added | 27,890 (sale 12,320 rent 15,570) | type,price,location,lat,lon,bath,purpose,bed,date,area | CC0 (Zameen origin in URLs) | Yes zip | Candidate Islamabad 2019 |
| Lahore plots muhammadanasmahmood | Lahore societies | updated 2022-12-19 | 92 | price,location,area | CC0 | Yes zip | Reference only, tiny |
| DHA Islamabad haqkhan | DHA Islamabad | updated 2024-10-17 | 25 | type,price,installments,location,area,bed,bath | CC0 | Yes zip | Reference only, tiny |
| FBR Lahore valuation SRO 1722(I)/2024 PDF (official) | Lahore 1,368 localities | 2024 (+2026 DHA amendment noted) | 81-page PDF | town,area/society,res/com plot Rs/marla,structure Rs/sqft | Official notification, no open licence | Yes PDF | **Feature/calibration layer**, label FBR tax value |
| PBS Monthly Review Nov 2026 PDF (official) | National urban/rural, 35 cities | base 2015-16, monthly | 18-page PDF | CPI, house-rent index urban 185.29 +5.58% YoY | Official, © PBS | Yes PDF | Time-index feature |
| World Bank CPI Pakistan API | National | 2000-2025 (26 pts) | JSON | FP.CPI.TOTL | CC BY 4.0 | Yes JSON | Inflation context |
| World Bank urban population API | National | 2000-2026 | JSON | SP.URB.TOTL | CC BY 4.0 | Yes JSON | Demand context |

### Catalogue-only (verified exists, not downloaded / not trained)

| Source | Cities | Years | Rows | Licence | Why not trained |
|---|---|---|---|---|---|
| Zenodo Lahore 50k zenodo.org/records/17476037 | Lahore | 2020-2024 | 50,000 claimed, 5.2MB xlsx | **None shown** | APPROVAL-NEEDED |
| OpenData Pakistan Property Data opendata.com.pk/dataset/property-data-for-pakistan | Islamabad,Rawalpindi,Lahore,Faisalabad,Karachi | 2018-19, updated 2021 | not stated (168,447 in re-upload) | **None shown**, Zameen origin | APPROVAL-NEEDED |
| isapakistan/forcasting_real_estate_lstm | various | 2018-19 | 168,447 | Unknown | APPROVAL-NEEDED |
| hassaanmustafavi/pakistan-real-estate-property-listings-dataset (Graana+Zameen) | all Pakistan | updated 2025-01-23 | not stated | CC0 uploader | Overlap/proportion unknown; inspect before use |
| zohaibkhandeveloper Multan Graana | Multan | updated 2026-08-10 | 180+ | MIT uploader | Tiny, no beds/date |
| saroshkhann Islamabad plots | Islamabad plots | updated 2026-09-29 | not verified | CC0 uploader | Plots only, fields unverified |
| swahajraza Karachi 2023 | Karachi | 2023 | not stated | Unknown | APPROVAL-NEEDED |
| sherafgunmetla Lahore rents | Lahore | not stated | not stated | Unknown | APPROVAL-NEEDED |
| ahmedembedded Pakistan houses | multiple | updated 2023-11-25 | not stated | MIT uploader, sources unnamed | Origin unverified |
| Glasgow housing inequalities researchdata.gla.ac.uk/1190 | urban Pakistan | deposited 2021 | 41MB zip | CC BY 4.0 | Survey data, not listings |
| PIDE Punjab valuation paper (Lahore+Faisalabad) | Lahore,Faisalabad | 2023 | no dataset file | none | Paper only |
| HF Hasnatkhan010/zameen-com-scrape-data | Islamabad | not stated | 500 | MIT uploader | Zameen scrape, small |
| HF osfarooq/zameen-property-data | — | — | empty (only .gitattributes) | none | Dead/empty |
| OLX Pakistan property dataset | — | — | none found (cars only) | — | No dataset; do not scrape |
| Lamudi Pakistan dataset | — | — | none found | — | No dataset; do not scrape |
| data.gov.pk | — | — | no portal found | — | Dead/not found; use opendata.com.pk |
| SBP EasyData house price index | metro | announced 2022, Zameen-sourced | series not retrievable | unverified | Blocked/unverified, not independent |
| PLRA/PULSE land records | Punjab | current | gated per-property | login/CNIC/fee | No price aggregates; do not bulk extract |
| LDA / DHA Lahore / Bahria official | Lahore | current | fee/ballot lists only | official pages | No market rate list published |

### What can now be trained that couldn't before
- Multi-city model: Lahore+Islamabad+Rawalpindi+Karachi+Quetta+Sukkur+Multan
  (Graana 62,778) instead of Lahore-only.
- **Plots**: 25,105 residential plots in Graana set — previously no plots.
- 2022 rent/sale with coordinates (Graana 22,770) — newer than 2018-19.
- Karachi premium + Islamabad rent/sale city models.
- FBR society tax-value as official calibration feature (55 cities exist).
- PBS/WB index series for time adjustment with official basis.
All subject to dedupe, overlap, schema harmonisation and licence-origin
review before training. Nothing above was trained in this sweep.

## APPROVAL-NEEDED (licence unclear — approval pending, do not train/redistribute)

| Source | Owner/contact route | Status |
|---|---|---|
| Zenodo Lahore 50k 2020-2024 | Zenodo record 17476037 author contact via record page | Approval pending |
| OpenData Pakistan Property Data | CHISEL LUMS / opendata.com.pk dataset page contact | Approval pending |
| isapakistan 168k re-upload | Kaggle user isapakistan via dataset discussion | Approval pending |
| swahajraza Karachi 2023 | Kaggle user swahajraza discussion | Approval pending |
| sherafgunmetla Lahore rents | Kaggle user sherafgunmetla discussion | Approval pending |
| Lahore rents 2022 balanced (already in raw) | OpenData Pakistan / original uploader | Approval pending |
| Portal-origin sets generally (Graana/Zameen scrapes with uploader CC0/MIT) | Graana/Zameen data/partnership contact | Approval pending for commercial use |

### Approval-request draft (per source type, short, still-learning tone)
> Assalam-o-Alaikum, main Hamza Abubaker hoon, Lahore se AI/Python student,
> abhi seekh raha hoon. Main aik learning project PropConfidence bana raha
> hoon jo property price estimate ke saath confidence range deta hai.
> Aap ka dataset [name/link] dekha — kya main isay apne project mein
> training/research ke liye istemal kar sakta hoon, source credit ke saath?
> Agar koi shart hai (non-commercial, attribution, share-alike) to bata
> dein, main usi par amal karunga. Agar ijazat nahi to main istemal nahi
> karunga. Shukriya.
Portal version adds: "hum listings scrape nahi karna chahte, official
permission/feed chahiye; pehle free listing aur leads ke badle data access
par baat ho sakti hai."
