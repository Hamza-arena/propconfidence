# PropConfidence — Attacker Round 1 (adversarial audit, fix nahi kiya)

Date: 2026-12-21 (PKT, raat). Scope: sirf audit. Koi code/model/data/config
change nahi hua, kuch push/deploy/PC par nahi gaya. Scratch scripts /tmp me thay.

**Execution blocker (pehle parho):** package ke content par execution-risk
notice aya, is liye attacker ne model code import, pickle load, tests run ya
live predict **nahi** kiya. Neeche ke numbers (a) `reports/validation.json`,
(b) clean CSVs par attacker ke apne independent checks (split hash khud
replicate karke), aur (c) source code ki plain reading se hain. Jahan live
run chahiye tha, wahan "not proven" likha hai — guess nahi lagaya. Live
edge-input/monotonicity/retrain attacks ke liye Hamza ki approval chahiye
ke package code run kiya jaye.

## Verdict (3 lines)
Overall band apna waada pura karta hai (80.9/89.4), lekin ye average do
nakamiyon ko chhupata hai: thin localities (test ka 42.8%) band se
statistically significant tor par bahar hain, aur Farm House/Flat/DHA
segments kamzor hain jabke confidence label unhe ignore karta hai.
Sale data me rent-jaisi qeematein (PKR 12,000–50,000) ghusi hui hain jo
bias metric ko tor deti hain (Bahria +120.2%), aur predict API par koi
input validation nahi — Plot (0 training rows) bhi DHA me confidently
price ho sakta hai.
2018–19 asking basis ki limit honest aur labelled hai; upar wali cheezein
us se alag, asal model/API bugs hain.

## Proven kamzoriyan (severity order me)

### 1. Thin localities: band waada torta hai, phir bhi estimate milta hai
- Evidence: thin n=2,005 (test 4,687 ka 42.8%), coverage80 77.3% (waada 80,
  −2.7pp, SE≈0.89pp, z≈−3.0, ≈54 zyada misses), coverage90 85.8% (waada 90,
  −4.2pp, SE≈0.67pp, z≈−6.3, ≈84 zyada misses). Ye noise nahi hai.
- Code reading: `predict_one` sirf `n==0` par withhold karta hai; 1–79
  training rows wali locality ko estimate milta hai, sirf label "low".
  Band thin ke liye explicitly widen nahi hota. DATASET-REQUIREMENTS kehta
  hai "no estimate when data is too thin" — implementation us se kamzor hai.
- Scale: 610 localities me 545 (89.3%) reference me thin hain; train split
  me 568 localities present, un me 531 ke <80 rows, 477 ke <30, 269 ke <5.
  84 localities ke kul sirf 1 row hai. Yani "610 societies coverage" ka
  matlab zyada tar naam hain, data nahi.
- Test method: validation.json + clean CSV par split replication
  (train 13,371 / cal 4,028 / test 4,687 bilkul reproduce hue).

### 2. Sale data me rent contamination + bias metric toota hua
- Clean sale me 17 rows PKR 100,000 se kam (14 rows <50,000), sab
  Upper/Lower Portion/Room: sab se sasti PKR 12,000 (Upper Portion, 3 marla),
  DHA me Room PKR 23,000, Bahria me Upper Portion PKR 25,000/30,000/32,000/
  35,000. Ye sale qeematein nahi, monthly rent lagti hain.
- Asar: Bahria test n=256 me ek PKR 25,000 wali row hai. Agar model use
  ~PKR 7.6m predict kare to akeli ye row Bahria ke mean bias me ≈+118pp
  dalti hai — reported Bahria bias +120.2% hai. Overall bias +21.91% aur
  dense +37.95% bhi isi tarah chand sasti rows se phoolay hue hain, jabke
  House bias sirf +2.93% hai. Mean-% bias is data par bekaar metric hai;
  median signed error report hi nahi hota.
- Chhupaya gaya segment: by_type sirf n≥20 wale types dikhata hai; test ke
  22 rows (Lower Portion 12, Penthouse 4, Room 3, Upper Portion 3) kisi
  segment me nahi. Train rows: Room sirf 2, Penthouse 4, Lower 22,
  Upper 44 — phir bhi API in types ko bina warning serve karta hai.
- Wajah code me hai: ppm outlier cut per-type global quantile hai; chhote
  types me contamination khud threshold gira deta hai (Upper/Lower/Room ka
  retained min ppm PKR 2,300–3,000 hai), is liye rent rows bach gayin.

### 3. Predict API: koi input validation nahi (code-proven, live run blocked)
- `predict_one`/`_prep` me area/beds/baths/type ki koi range check nahi.
  Cleaning ke bounds (area 0.5–500, rooms ≤30) predict par enforce nahi.
  Train ranges: Flat area max 14.4 marla, House beds max 12, Farm max
  480 marla — is se bahar extrapolation bina flag ke hoga (negative/zero/
  10,000 marla area bhi code me kahin reject nahi hota).
- Unknown property type: OneHot `handle_unknown="ignore"` hai aur
  confidence sirf locality rows + band width se banta hai. Concrete example:
  "Plot" ke training rows 0 hain (raw data me bhi Plot nahi), lekin
  DHA Defence (train rows 1,007) me Plot input ko type ki wajah se na
  withhold milega na low — width ≤0.8 ho to "high" bhi mil sakta hai.
  Lahore me plot ek bara segment hai; model use chup chaap house-jaisa
  price karega.
- Missing fields: row me `locality`/`property_type`/`area_marla` key na ho
  to `_prep` column access par crash karega (KeyError); HTTP serve me koi
  try/except nahi, bad JSON/missing field par connection gir jayega,
  error response nahi milega. CLI beds/baths default 0 hai (=missing flag).
- Confidence label segment performance ignore karta hai: type, missing
  rooms (clean ka 23.0%, Farm ka 55.5%), area extrapolation — kuch bhi
  label me nahi. "High" sirf 6 localities ko mil sakta hai (train ≥300:
  DHA, Bahria, Johar, Allama Iqbal, Askari, Model Town) aur un me DHA
  sab se kamzor hai (neeche dekho).

### 4. Segment nakamiyan jo headline chhupata hai
- Farm House: n=39 test (train 131), MdAPE 38.54%, PPE10 12.8%, PPE20
  28.2%, coverage80 69.2%, median band90 width 157.2% of estimate.
  Farm ka median area 140 marla hai, 55.5% missing rooms, aur locality
  median-ppm feature house-dominated hai (Cantt: all-type median ppm
  PKR 2,083,333 vs farm median 232,143 — 9x farq feature me jata hai).
- Flat: n=247, MdAPE 17.27%, coverage80 74.5% (−5.5pp, z≈−2.2),
  width 110.0%.
- DHA Defence: n=685 (test ka sab se bara locality), MdAPE 19.7%,
  PPE10 26.4%, PPE20 sirf 50.9% (House overall 65.7% se −14.8pp, z≈−8.2),
  bias +29.52%, width 101.6%. DHA house ppm p10→p90 PKR 1.75m→3.75m
  (2.14x) hai aur phase/block feature hi nahi — model ke paas DHA ke andar
  farq samajhne ka zariya nahi. Phir bhi DHA "high confidence" eligible hai.
- Band width overall bhi bari hai: median band90 width estimate ka 76.3%.
  Coverage waada pura hai lekin band itna chaura hai ke faislay me kamzor
  hai — ye honesty hai, magar product value par sawal hai.

### 5. 2026 scenario factor dead config hai
- `config.json` me `index_factor_2019_to_2026` 1.6/2.0/2.5 hai, lekin
  src/README me is ka koi istemal nahi (grep: sirf config me mila).
  `predict` sirf 2018–19 estimate + basis warning deta hai, scenario
  fields nahi. Jo consumer config dekh kar samjhe ke 2026 range milegi,
  use khud multiply karna parega — aur jo na kare, wo 2019 ki qeemat
  aaj ki samajh kar dikha sakta hai. Basis warning mitigation hai, fix nahi.

### 6. Density tier ki do definitions apas me takrati hain
- Reference CSV tier full-data rows par hai (dense ≥300: 14 localities);
  predict/validation tier train rows (~60%) par hai. Nateeja: reference ke
  14 dense me se 8 predict me medium hain; 51 medium me se 28 predict me
  thin. Ek hi locality do jagah do tier — consumer confuse hoga, aur
  "dense coverage 82.7/92.3" sirf 6 localities (test n=1,369) ki kahani hai.

### 7. Cleaning ka global ppm cut sasti/mehngi asal listings kaat-ta hai
- House retained ppm range PKR 750,000–4,562,500 hai kyunke cut global
  per-type hai, locality-wise nahi. Quarantine ke 211 houses me 105 saste
  side (<750k ppm, Chinar Bagh 9, Shahdara 5, Khayaban-E-Amin 4…) aur 106
  mehnge side ke hain. Sasti localities ki asal qeematein training se
  kat-ti hain, jis se un localities me over-prediction ka risk hai
  (magnitude live run ke baghair measure nahi hua).

### 8. Near-duplicate leakage ka darwaza khula hai (magnitude not proven)
- Group split exact key (locality|type|area.1|bed|bath) ko rokta hai —
  ye hold hua. Lekin same locality/type/area/price, sirf bed/bath farq
  wale 2,459 groups (8,490 rows) splits me phailay hain; area ±1 marla
  rounding variant wale 140 groups (302 rows) bhi. Ye sab same property
  nahi hain (round prices aam hain), lekin relisted/duplicate listings ka
  kuch hissa train/test dono me ho sakta hai aur MdAPE ko flatter kar
  sakta hai. Property-level ID ke ilawa koi dedup signal istemal nahi hua.
- Coordinates: 22,086 rows ke sirf 2,581 unique lat/long, ek coordinate
  par max 305 rows (locality centroid lagta hai), 9 rows Lahore bbox se
  bahar (lat 33.75 tak, Islamabad side). Lat/long feature me istemal hi
  nahi hota, is liye abhi nuqsan nahi — lekin "coordinates available"
  samajh kar istemal kiya to ye data dhoka dega.

### 9. Temporal drift test hi nahi hua
- Data Aug 2018–Aug 2019 hai; House median ppm 2018 me PKR 1,916,667 aur
  2019 me 2,076,923 (+8.4%). Split random-grouped hai (test me 11.2% rows
  2018 ke), date feature nahi, temporal holdout nahi. Model kal ki qeemat
  par kitna girta hai, ye measure hi nahi — aur asal istemal hamesha
  "future" par hoga. Ye 2018–19 basis wali known limit se alag hai:
  basis purana hai ye pata hai, lekin drift-sensitivity unknown hai.

### 10. Tests aur artifact kamzor hain
- 4 tests me coverage test sirf stored validation.json ki wide range
  (80-band 75–86, 90-band 84–95) check karta hai — segment coverage,
  band80 containment, monotonicity, edge inputs, unknown type, kuch test
  nahi. Model kharab ho jaye to bhi purani JSON pass kar degi.
- Artifact sirf pickle hai; core docstring "pickle + metadata json" kehta
  hai lekin metadata file banti hi nahi (na version, na sklearn version,
  na checksum). Pickle load = code execution risk agar file kahin se
  replace ho jaye; portability sklearn version par munhasir hai.
- Validation report me area-band, price-band, missing-rooms segment
  performance hai hi nahi (test me missing-rooms 952 rows, 20.3%), is liye
  attacker un segments ko numbers se na prove kar saka na clear kar saka.

## Attacks jo FAIL hue (model hold kar gaya)
- Overall coverage: 80.9% (waada 80, z≈+1.5) aur 89.4% (waada 90,
  z≈−1.4) — dono statistical noise ke andar. Headline jhoota nahi hai.
- Medium (84.6/91.7, n=1,313) aur dense (82.7/92.3, n=1,369) coverage
  waade par ya upar hai. House segment (n=4,379, test ka 93.4%) MdAPE
  13.9%, coverage 81.5/89.6 — theek hai.
- Split reproducibility: attacker ne key/hash khud replicate kiya,
  13,371/4,028/4,687 exact mile; density segments se weighted coverage
  80.92/89.35 bhi reported se match. Numbers internally consistent hain.
- Clean data me property_id duplicates 0, exact feature+price duplicates
  0; area_marla = area_sqft/225 exact; ppm consistency exact.
- Locality stats (median ppm, rows) sirf train se bante hain (code
  reading) — target leakage wahan nahi. Licence-unclear 2022 rent file
  training path me kahin nahi. Unknown locality par withhold logic
  code me mojood hai (n=0 → low + withhold), aur test set me bhi 35 rows
  unseen localities ke thay jin par validation chala.
- Basis labelling har jagah honest hai: README, config, predict output,
  DATA-SOURCES me 20-year gap saaf likha hai. Ye kamzori nahi hai.

## Hypotheses jo prove nahi ho sakin (live run chahiye)
- Monotonicity: bara area → zyada qeemat hamesha? Quantile crossing
  (point estimate band80/90 se bahar) kitni dafa? Code band ko sort
  karta hai lekin point ko band ke andar clip nahi karta — frequency
  unknown.
- Edge inputs ke asal outputs (negative area, 500-marla flat, 30 beds,
  Plot in DHA ka exact estimate/confidence) — code path proven hai,
  numbers nahi.
- Area-band / price-band / missing-rooms segment MdAPE aur coverage.
- Near-duplicate leakage se MdAPE kitna flatter hua (sensitivity test:
  sakht dedup ke baad dobara validation).
- Retrain reproducibility: dobara train karne par wahi numbers ate hain
  ya nahi; tests asal me pass hote hain ya nahi (reported 4/4 verify
  nahi ho saka execution blocker ki wajah se).
- Identical-feature groups me qeemat ka spread bara hai (≥5 rows wale
  749 groups me max/min ratio median 1.63, p90 2.43) — ye irreducible
  heterogeneity hai ya missing features (phase/condition/age) ka asar,
  ye alag karna live experiments mangta hai.

## Fixer queue (order me; har fix ke saath metric jo behtar hona chahiye)
1. Thin-locality band: per-density (ya per-locality-rows) conformal
   calibration, ya n<80 par withhold/band-widen rule jo requirements se
   match kare. Metric: thin coverage80 ≥79% aur coverage90 ≥88.5%
   (n≈2,000 par waade ke noise andar), overall coverage na gire.
2. Rent contamination saaf karo: sale ke liye absolute floor + per-type
   chhote groups par sakht rule; Upper/Lower/Room/Penthouse ya to data
   barhao ya API par withhold/low-with-reason. Bias ko median signed
   error se badlo (mean bhi rakho to trimmed). Metric: clean sale me
   PKR 100k se kam rows = 0; Bahria bias dobara measure ho aur
   single-row sensitivity report ho; by_type me tamam types (n chhota ho
   to bhi, n ke saath).
3. Input validation layer: area/rooms range per type, unknown type
   (khaas Plot) par withhold ya explicit "unsupported type", missing
   field par saaf error (HTTP 400), extrapolation flag confidence me.
   Metric: edge-input test suite (kam az kam upar wale cases) pass;
   Plot-in-DHA confidently price na ho.
4. Confidence label segment-aware banao: type (Farm/Flat), locality
   performance (DHA), missing rooms, width — sab label me. Metric:
   "high" labelled predictions ka asal coverage/MdAPE alag se report ho
   aur waade par ho; DHA/Farm high na mile jab tak numbers theek na hon.
5. Farm/Flat alag handle karo: type-specific locality ppm feature,
   farm ke liye alag model ya withhold jab tak data na barhe. Metric:
   Farm MdAPE 38.54% se neeche aur coverage80 75%+ (ya withhold rate
   report ho); Flat coverage80 74.5% → 78%+.
6. 2026 scenario predict output me do (low/central/high fields, low
   confidence label ke saath) ya config se factor hata do — dead config
   na rakho. Metric: predict output me scenario fields ya config saaf.
7. Density tier ek definition: reference aur predict dono ek hi rows
   basis par. Metric: tier mismatch localities = 0.
8. Outlier cut locality-aware karo (locality ke andar ppm quantile, ya
   global + locality dono). Metric: sasti localities ki quarantine
   share report ho; thin/cheap segment coverage dobara measure ho.
9. Sakht dedup sensitivity: area±1/bed-bath-variant near-dups ko ek
   group me rakh kar validation dobara chalao aur farq report karo.
   Metric: MdAPE/coverage ka delta published ho, chaahe chhota hi ho.
10. Temporal holdout add karo (2018 train → 2019 test ya last-quarter
    test). Metric: temporal MdAPE/coverage report me ho.
11. Tests barhao: segment coverage gates, edge inputs, monotonicity
    sample, band containment; coverage test stored JSON nahi, fresh
    validation par ho. Artifact ke saath metadata json (version,
    sklearn version, trained rows, date) aur checksum. Metric: upar
    wali har kamzori ke liye ek failing-then-passing test.

## Basis limit vs asal bug (alag rakho)
Known/honest limit: 2018–19 asking prices, sold nahi, current nahi;
20 saal ka open data mojood nahi; band chaura hai kyunke data hi itna
hi kehta hai. In par model ko ilzaam nahi.
Asal bugs: thin coverage ka waada torna, rent rows, bias metric, input
validation ki kami, Plot jaisi unsupported type ka confident price,
dead 2026 config, tier mismatch, segment-blind confidence. Ye sab
isi data par fix ho sakte hain, naye data ka intezar kiye baghair.
