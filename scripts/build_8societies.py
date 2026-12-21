"""PropConfidence limited task: 8 Lahore societies, current-year 2026 ready.

Base model trains on dated 2018-19 CC0 asking data (8 societies only).
Later snapshots (Talha Lahore housing ~2023, Graana big ~2024/25, Graana
2022 Lahore rent) are used ONLY for time calibration + backtest, because
their exact listing dates are uncertain. FBR 2024 is an official floor
cross-check. 2026 factor = snapshot/base matched ratio x damped index
growth to 2026, per society, with low/high uncertainty. Never exact.
"""
from __future__ import annotations
import io, json, pickle, re, sys, zipfile
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from propconfidence.core import train_and_validate, load_config, predict_one  # noqa

SOC = ["DHA Defence","Bahria Town","Johar Town","Gulberg","Model Town","Cantt","Wapda Town","Allama Iqbal Town"]

def norm_soc(s):
    s = str(s).lower()
    if "bahria orchard" in s or "dha rahbar" in s or "dha 11" in s or "model town extension" in s:
        return None
    if re.search(r"\bdha\b|dha defence|defence housing", s): return "DHA Defence"
    if "bahria town" in s: return "Bahria Town"
    if "johar town" in s: return "Johar Town"
    if re.search(r"\bgulberg\b", s): return "Gulberg"
    if "model town" in s: return "Model Town"
    if re.search(r"\bcantt\b|cantonment", s): return "Cantt"
    if "wapda town" in s: return "Wapda Town"
    if "allama iqbal town" in s or re.search(r"\biqbal town\b", s): return "Allama Iqbal Town"
    return None

def area_marla(a):
    m = re.search(r"([\d.]+)\s*(kanal|marla|sq)", str(a).lower())
    if not m: return np.nan
    v = float(m.group(1))
    return v*20 if m.group(2)=="kanal" else v if m.group(2)=="marla" else v/225

def price_pkr(p):
    m = re.search(r"([\d.]+)\s*(crore|lakh|lac)?", str(p).lower().replace(",",""))
    if not m: return np.nan
    v = float(m.group(1))
    return v*1e7 if m.group(2)=="crore" else v*1e5 if m.group(2) in ("lakh","lac") else v

def readz(z, n):
    with zipfile.ZipFile(ROOT/z) as f:
        with f.open(n) as fh: return pd.read_csv(fh, low_memory=False)

def harmonise(df, soc_col, price, marla, beds, baths, ptype, source, year_label):
    out = pd.DataFrame({
        "locality": df[soc_col].map(norm_soc),
        "asking_price_pkr": price, "area_marla": marla,
        "bedrooms": pd.to_numeric(beds, errors="coerce"),
        "bathrooms": pd.to_numeric(baths, errors="coerce"),
        "property_type": ptype, "source": source, "year_label": year_label})
    out = out[out.locality.notna()].copy()
    out["price_per_marla_pkr"] = out.asking_price_pkr / out.area_marla
    return out

def clean8(df, min_price=1e6):
    """Quarantine impossible/outlier rows per society+type; dedupe near-identical."""
    reasons = pd.Series("", index=df.index)
    reasons[df.asking_price_pkr.isna() | (df.asking_price_pkr < min_price)] += "bad_price;"
    reasons[df.area_marla.isna() | ~df.area_marla.between(1, 100)] += "bad_area;"
    reasons[(df.bedrooms > 30) | (df.bathrooms > 30)] += "impossible_rooms;"
    ok = reasons == ""
    for (soc, t), g in df[ok].groupby(["locality","property_type"]):
        if len(g) >= 40:
            lo, hi = g.price_per_marla_pkr.quantile([0.01, 0.99])
            bad = g.index[(g.price_per_marla_pkr < lo) | (g.price_per_marla_pkr > hi)]
            reasons.loc[bad] += "ppm_outlier;"
    q = df[reasons != ""].copy(); q["quarantine_reason"] = reasons[reasons != ""]
    d = df[reasons == ""].copy()
    before = len(d)
    key = (d.locality+"|"+d.property_type+"|"+d.area_marla.round(1).astype(str)+"|"
           +d.bedrooms.fillna(0).astype(str)+"|"+d.bathrooms.fillna(0).astype(str)
           +"|"+d.asking_price_pkr.astype(str))
    d = d[~key.duplicated(keep="first")]
    return d.reset_index(drop=True), q.reset_index(drop=True), int(before-len(d))

def matched_ratio(base, snap):
    """Median ppm ratio per society, area-band matched (houses), weighted."""
    bands = [(2,7),(7,12),(12,25),(25,60)]
    out = {}
    for soc in SOC:
        ratios, weights = [], []
        for lo, hi in bands:
            b = base[(base.locality==soc)&(base.property_type=="House")&base.area_marla.between(lo,hi, inclusive="left")]
            s = snap[(snap.locality==soc)&(snap.property_type=="House")&snap.area_marla.between(lo,hi, inclusive="left")]
            if len(b) >= 20 and len(s) >= 15:
                ratios.append(s.price_per_marla_pkr.median()/b.price_per_marla_pkr.median())
                weights.append(min(len(b), len(s)))
        out[soc] = (float(np.average(ratios, weights=weights)) if ratios else None,
                    int(sum(weights)), [round(r,3) for r in ratios])
    return out

def main():
    cfg = load_config()
    # --- sources ---
    base_raw = pd.read_csv(ROOT/"data/clean/sale_clean.csv")
    base = harmonise(base_raw, "locality", base_raw.asking_price_pkr, base_raw.area_marla,
                     base_raw.bedrooms, base_raw.bathrooms, base_raw.property_type,
                     "zameen_cc0_2018_2019", "2018-19")
    base = base[base.property_type.isin(["House","Flat"])]
    g = readz("data/raw/extra-sources/hassaanmustafavi_graana-com-real-estate-dataset-pakistan.zip","cleaned_data_graana.csv")
    g = g[(g.location_city=="Lahore") & (g.purpose=="For Sale") & g.type.isin(["House","Flat"])]
    graana = harmonise(g, "location", g.price.map(price_pkr), g.area.map(area_marla),
                       g.bedroom, g.bath, g.type, "graana_big_cc0_uploader", "~2024/25 scrape, date uncertain")
    t = readz("data/raw/extra-sources/talhabarkaatahmad_housing-prices-in-lahore-pakistan.zip","lahore_housing_prices.csv")
    t = t[t.Type.isin(["House","Flat"])]
    talha = harmonise(t, "Location", pd.to_numeric(t.Price, errors="coerce"), t.Area.map(area_marla),
                      t["Bedroom(s)"], t["Bath(s)"], t.Type, "talha_lahore_housing_cc0_uploader", "~2023, date uncertain")
    # rent backtest sources
    r2 = readz("data/raw/extra-sources/huzzefakhan_pakistans-1st-online-real-estate-data-set.zip","graana.csv")
    r2 = r2[(r2.city_name=="Lahore") & (r2.purpose=="rent")]
    rent22 = harmonise(r2, "area_name", pd.to_numeric(r2.price, errors="coerce"),
                       pd.to_numeric(r2["size"], errors="coerce"), r2.bed, r2.bath,
                       pd.Series("House", index=r2.index), "graana_2022_lahore_rent", "2022-11")
    rb = pd.read_csv(ROOT/"data/clean/rent_clean.csv")
    rent_base = harmonise(rb, "locality", rb.asking_price_pkr, rb.area_marla, rb.bedrooms,
                          rb.bathrooms, pd.Series("House", index=rb.index), "zameen_cc0_rent", "2018-19")

    frames, counts, quarantine_all = {}, {}, []
    for name, df in [("base_2018_19",base),("graana_big",graana),("talha",talha),
                     ("rent_2022",rent22),("rent_base",rent_base)]:
        clean, q, dup = clean8(df, min_price=5000 if "rent" in name else 1e6)
        frames[name] = clean; quarantine_all.append(q.assign(dataset=name))
        counts[name] = {"rows_in_8soc": int(len(df)), "clean": int(len(clean)),
                        "quarantined": int(len(q)), "duplicates_removed": dup,
                        "per_society_clean": clean.locality.value_counts().reindex(SOC).fillna(0).astype(int).to_dict()}
    # cross-source dedupe check (same society/type/area/rooms/price in base & snapshots)
    def keys(d):
        return set(d.locality+"|"+d.property_type+"|"+d.area_marla.round(1).astype(str)+"|"
                   +d.bedrooms.fillna(0).astype(str)+"|"+d.asking_price_pkr.astype(str))
    overlap = {"base_vs_graana_big": len(keys(frames["base_2018_19"]) & keys(frames["graana_big"])),
               "base_vs_talha": len(keys(frames["base_2018_19"]) & keys(frames["talha"]))}
    (ROOT/"data/clean").mkdir(parents=True, exist_ok=True)
    frames["base_2018_19"].to_csv(ROOT/"data/clean/eight_societies_base_clean.csv", index=False)
    pd.concat([frames["graana_big"], frames["talha"]]).to_csv(ROOT/"data/clean/eight_societies_snapshots_clean.csv", index=False)
    pd.concat(quarantine_all).to_csv(ROOT/"data/clean/eight_societies_quarantine.csv", index=False)

    # --- train base model, 8 societies only ---
    train_df = frames["base_2018_19"].copy()
    train_df["missing_rooms_data"] = ((train_df.bedrooms.fillna(0)==0)|(train_df.bathrooms.fillna(0)==0)).astype(int)
    artifact, results = train_and_validate(train_df, cfg)
    # per-society metrics already in top_localities if n>=80; ensure all 8 present note
    results["societies"] = SOC
    results["basis"] = "8 societies, 2018-19 asking (CC0), not sold"

    # --- calibration ---
    # CPI (World Bank): 2019=182.32, 2022=262.62, 2023=343.42, 2024=386.80, 2025=400.52; 2026 est +5%
    cpi = {2019:182.32, 2022:262.62, 2023:343.42, 2024:386.80, 2025:400.52, 2026:400.52*1.05}
    ratio_talha = matched_ratio(frames["base_2018_19"], frames["talha"])     # ~2023
    ratio_graana = matched_ratio(frames["base_2018_19"], frames["graana_big"]) # ~2024/25
    # FBR 2024 residential open-plot Rs/marla (SRO 1722/2024), extracted rows; Cantt/DHA phases median of listed phases
    fbr_plot = {"DHA Defence":1550000,"Bahria Town":1350600,"Johar Town":1570600,"Gulberg":2464400,
                "Model Town":1619400,"Cantt":2410500,"Wapda Town":1155600,"Allama Iqbal Town":None}
    calib = {}
    for soc in SOC:
        ests = []
        rt, wt, _ = ratio_talha[soc]; rg, wg, _ = ratio_graana[soc]
        # damped index growth snapshot->2026 (house prices lag CPI; exponent 0.6)
        if rt: ests.append((rt * (cpi[2026]/cpi[2023])**0.6, wt, "talha~2023"))
        if rg: ests.append((rg * (cpi[2026]/cpi[2025])**0.6, wg, "graana~2024/25"))
        if ests:
            central = float(np.average([e[0] for e in ests], weights=[e[1] for e in ests]))
            spread = max(e[0] for e in ests)/min(e[0] for e in ests) if len(ests)>1 else 1.25
            unc = max(0.12, min(0.35, (spread-1)/2 + 0.08))
        else:
            central, unc = 2.0, 0.35
        base_ppm = float(frames["base_2018_19"][(frames["base_2018_19"].locality==soc)&(frames["base_2018_19"].property_type=="House")].price_per_marla_pkr.median())
        fbr = fbr_plot[soc]
        calib[soc] = {
            "factor_2026_central": round(central,3),
            "factor_2026_low": round(central*(1-unc),3), "factor_2026_high": round(central*(1+unc),3),
            "uncertainty_pct": round(unc*100,1),
            "ratio_talha_2023_vs_base": round(rt,3) if rt else None, "talha_weight": wt,
            "ratio_graana_2024_25_vs_base": round(rg,3) if rg else None, "graana_weight": wg,
            "base_median_house_ppm_2018_19": round(base_ppm),
            "implied_2026_median_house_ppm": round(base_ppm*central),
            "fbr_2024_residential_plot_pkr_per_marla": fbr,
            "fbr_floor_vs_implied_2026_ppm": round(fbr/(base_ppm*central),3) if fbr else None,
            "basis": "snapshot matched ratio x damped CPI growth; asking basis; NOT exact, NOT sold price"}
    artifact["calibration_2026"] = calib
    artifact["societies"] = SOC
    artifact["supported_societies"] = SOC
    artifact["supported_types"] = ["House","Flat"]
    with open(ROOT/"artifacts/propconfidence_8societies_model.pkl","wb") as f: pickle.dump(artifact, f)

    # --- backtest: CPI-only time adjustment vs actual snapshot ratios ---
    bt = {}
    for name, ratios, yr in [("talha_2023", ratio_talha, 2023), ("graana_2024_25", ratio_graana, 2025)]:
        cpi_factor = cpi[yr]/cpi[2019]
        errs = {}
        for soc in SOC:
            r, w, _ = ratios[soc]
            if r: errs[soc] = round((cpi_factor-r)/r*100,1)
        bt[name] = {"cpi_only_factor_from_2019": round(cpi_factor,3),
                    "error_pct_by_society": errs,
                    "median_abs_error_pct": round(float(np.median([abs(v) for v in errs.values()])),1) if errs else None,
                    "note": "positive = CPI-only over-predicts house asking growth"}
    # rent backtest 2019->2022
    rr = matched_ratio(frames["rent_base"], frames["rent_2022"])
    bt["rent_2022"] = {"cpi_only_factor_from_2019": round(cpi[2022]/cpi[2019],3),
                       "actual_rent_ratio_by_society": {s:(round(rr[s][0],3) if rr[s][0] else None) for s in SOC},
                       "note": "Lahore Graana 2022 is rent-only; no 2022 sale backtest possible from it"}

    report = {"counts": counts, "cross_source_overlap_keys": overlap,
              "validation": results, "calibration_2026": calib, "backtest": bt,
              "cpi_used": cpi,
              "limitations": ["asking not sold","snapshot dates uncertain (Talha ~2023, Graana big ~2024/25)",
                              "Cantt absent in Graana big; Allama Iqbal Town tiny in Graana big",
                              "FBR is tax floor for open plot, not house market price",
                              "2026 factor is scenario estimate with uncertainty, calibrate with verified current listings"]}
    (ROOT/"reports/eight_societies_2026.json").write_text(json.dumps(report, indent=1))
    print(json.dumps({"counts":counts,"overlap":overlap,"overall":results["overall"],
                      "per_society":results["top_localities"],"calibration":calib,"backtest":bt}, indent=1))

if __name__ == "__main__":
    main()
