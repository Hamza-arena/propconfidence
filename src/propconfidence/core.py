"""PropConfidence core: cleaning, training, conformal confidence, validation.

Design for portability: everything path-relative, config in config.json,
artifact is a single pickle + metadata json. No web framework required.
"""
from __future__ import annotations
import hashlib, json, os, pickle, re
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

ROOT = Path(os.environ.get("PROPCONFIDENCE_HOME", Path(__file__).resolve().parents[2]))

ALIASES = {
    "dha defence": "DHA Defence", "dha": "DHA Defence",
    "bahria town": "Bahria Town", "johar town": "Johar Town",
    "gulberg": "Gulberg", "model town": "Model Town", "cantt": "Cantt",
    "allama iqbal town": "Allama Iqbal Town", "askari": "Askari",
    "eme society": "EME Society", "wapda town": "Wapda Town",
}

def load_config(root: Path = ROOT) -> dict:
    return json.loads((root / "config.json").read_text())

def normalize_locality(name) -> str:
    s = re.sub(r"\s+", " ", str(name or "")).strip()
    return ALIASES.get(s.lower(), s.title() if s.isupper() or s.islower() else s)

# ---------------- cleaning ----------------
def clean_sale(df: pd.DataFrame, cfg: dict) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    report = {"rows_in": int(len(df))}
    df = df.copy()
    df["locality"] = df["locality"].map(normalize_locality)
    df["property_type"] = df["property_type"].astype(str).str.strip().str.title()
    for c in ["asking_price_pkr", "area_marla", "bedrooms", "bathrooms"]:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df["missing_rooms_data"] = ((df.bedrooms.fillna(0) == 0) | (df.bathrooms.fillna(0) == 0)).astype(int)
    reasons = pd.Series("", index=df.index)
    reasons[df.asking_price_pkr.isna() | (df.asking_price_pkr <= 0)] += "bad_price;"
    reasons[df.area_marla.isna() | (df.area_marla < 0.5) | (df.area_marla > 500)] += "bad_area;"
    reasons[(df.bedrooms > 30) | (df.bathrooms > 30)] += "impossible_rooms;"
    reasons[df.locality == ""] += "missing_locality;"
    df["price_per_marla_pkr"] = df.asking_price_pkr / df.area_marla
    for t, g in df.groupby("property_type"):
        lo, hi = g.price_per_marla_pkr.quantile([cfg["outlier_p_low"], cfg["outlier_p_high"]])
        reasons.loc[g.index[(g.price_per_marla_pkr < lo) | (g.price_per_marla_pkr > hi)]] += "ppm_outlier;"
    quarantine = df[reasons != ""].copy(); quarantine["quarantine_reason"] = reasons[reasons != ""]
    df = df[reasons == ""].copy()
    report["quarantined"] = int(len(quarantine))
    report["quarantine_reasons"] = quarantine.quarantine_reason.str.rstrip(";").str.split(";").explode().value_counts().to_dict() if len(quarantine) else {}
    before = len(df)
    df = df.drop_duplicates(subset=["property_id"], keep="first")
    df["_near"] = (df.locality + "|" + df.property_type + "|" + df.area_marla.round(1).astype(str)
                   + "|" + df.bedrooms.fillna(0).astype(str) + "|" + df.bathrooms.fillna(0).astype(str)
                   + "|" + (df.asking_price_pkr / 100000).round(0).astype(str))
    df = df.drop_duplicates(subset=["_near"], keep="first").drop(columns=["_near"])
    report["duplicates_removed"] = int(before - len(df))
    report["rows_clean"] = int(len(df))
    report["localities"] = int(df.locality.nunique())
    report["missing_rooms"] = int(df.missing_rooms_data.sum())
    return df.reset_index(drop=True), quarantine.reset_index(drop=True), report

def society_reference(sale: pd.DataFrame, rent: pd.DataFrame) -> pd.DataFrame:
    g = sale.groupby("locality").agg(sale_rows=("asking_price_pkr", "size"),
        median_price_pkr=("asking_price_pkr", "median"),
        median_price_per_marla=("price_per_marla_pkr", "median"),
        median_area_marla=("area_marla", "median")).reset_index()
    r = rent.groupby("locality").size().rename("rent_rows").reset_index()
    g = g.merge(r, on="locality", how="left"); g["rent_rows"] = g.rent_rows.fillna(0).astype(int)
    g["density_tier"] = pd.cut(g.sale_rows, [-1, 79, 299, 10**9], labels=["thin", "medium", "dense"])
    return g.sort_values("sale_rows", ascending=False).reset_index(drop=True)

# ---------------- model ----------------
FEATURES_NUM = ["area_marla", "bedrooms", "bathrooms", "missing_rooms_data",
                "locality_median_ppm_log", "locality_rows_log",
                "locality_type_median_ppm_log", "locality_band_median_ppm_log",
                "log_area_marla", "rooms_per_marla"]
FEATURES_CAT = ["locality", "property_type", "locality_type", "locality_area_band"]

def _area_band(a):
    try: a = float(a)
    except Exception: return "unknown"
    for lo, hi, name in [(0,3,"<=3"),(3,7,"3-7"),(7,12,"7-12"),(12,25,"12-25"),(25,60,"25-60")]:
        if lo < a <= hi or (lo == 0 and a <= hi): return name
    return ">60"

def _prep(df, stats):
    X = df.copy()
    X["locality"] = X["locality"].map(normalize_locality)
    X["property_type"] = X["property_type"].astype(str).str.strip().str.title()
    for c in ["area_marla", "bedrooms", "bathrooms"]:
        X[c] = pd.to_numeric(X[c], errors="coerce")
    X["missing_rooms_data"] = ((X.bedrooms.fillna(0) == 0) | (X.bathrooms.fillna(0) == 0)).astype(int)
    X["bedrooms"] = X.bedrooms.replace(0, np.nan); X["bathrooms"] = X.bathrooms.replace(0, np.nan)
    med = X["locality"].map(stats["median_ppm"]).fillna(stats["global_median_ppm"])
    X["locality_median_ppm_log"] = np.log(med)
    X["locality_rows_log"] = np.log1p(X["locality"].map(stats["rows"]).fillna(0))
    # Adversarial-loop fixes: society x type / society x area-band evidence
    X["locality_type"] = X["locality"] + "|" + X["property_type"]
    X["area_band"] = X["area_marla"].map(_area_band)
    X["locality_area_band"] = X["locality"] + "|" + X["area_band"]
    lt = X["locality_type"].map(stats.get("median_ppm_locality_type", {})).fillna(med)
    lb = X["locality_area_band"].map(stats.get("median_ppm_locality_band", {})).fillna(med)
    X["locality_type_median_ppm_log"] = np.log(lt)
    X["locality_band_median_ppm_log"] = np.log(lb)
    X["log_area_marla"] = np.log(X["area_marla"].clip(lower=0.1))
    X["rooms_per_marla"] = (X["bedrooms"].fillna(0) + X["bathrooms"].fillna(0)) / X["area_marla"].clip(lower=0.1)
    return X[FEATURES_NUM + FEATURES_CAT]

def _make(loss, alpha=None):
    kw = dict(loss=loss, max_iter=400, learning_rate=0.06, max_leaf_nodes=63,
              min_samples_leaf=20, random_state=42)
    if alpha is not None: kw["quantile"] = alpha
    pre = ColumnTransformer([
        ("num", "passthrough", FEATURES_NUM),
        ("cat", OneHotEncoder(handle_unknown="ignore", min_frequency=30, sparse_output=False), FEATURES_CAT)])
    return Pipeline([("pre", pre), ("gbm", HistGradientBoostingRegressor(**kw))])

def _group_split(df, cfg):
    key = (df.locality + "|" + df.property_type + "|" + df.area_marla.round(1).astype(str)
           + "|" + df.bedrooms.fillna(0).astype(str) + "|" + df.bathrooms.fillna(0).astype(str))
    h = key.map(lambda s: int(hashlib.md5(s.encode()).hexdigest()[:8], 16) % 100)
    return df[h < 60].copy(), df[(h >= 60) & (h < 80)].copy(), df[h >= 80].copy()

def train_and_validate(sale: pd.DataFrame, cfg: dict) -> tuple[dict, dict]:
    train, cal, test = _group_split(sale, cfg)
    _tr = train.assign(_lt=train.locality+"|"+train.property_type,
                       _lb=train.locality+"|"+train.area_marla.map(_area_band))
    stats = {"median_ppm": train.groupby("locality").price_per_marla_pkr.median().to_dict(),
             "median_ppm_locality_type": _tr.groupby("_lt").price_per_marla_pkr.median().to_dict(),
             "median_ppm_locality_band": _tr.groupby("_lb").price_per_marla_pkr.median().to_dict(),
             "rows": train.groupby("locality").size().to_dict(),
             "global_median_ppm": float(train.price_per_marla_pkr.median())}
    # Fixer approach: price-per-marla target (area scaling learned via features)
    y = lambda d: np.log((d.asking_price_pkr / d.area_marla).values)
    models = {"point": _make("quantile", 0.50), "q10": _make("quantile", 0.10),
              "q90": _make("quantile", 0.90), "q05": _make("quantile", 0.05), "q95": _make("quantile", 0.95)}
    for m in models.values(): m.fit(_prep(train, stats), y(train))
    # Conformalized quantile regression calibration (measured band, not guessed)
    def band(d, lo_k, hi_k, alpha):
        lo = np.exp(models[lo_k].predict(_prep(d, stats))) * d.area_marla.values
        hi = np.exp(models[hi_k].predict(_prep(d, stats))) * d.area_marla.values
        return np.minimum(lo, hi), np.maximum(lo, hi)
    cal_lo80, cal_hi80 = band(cal, "q10", "q90", .2)
    cal_lo90, cal_hi90 = band(cal, "q05", "q95", .1)
    def cqr_q(lo, hi, actual, alpha):
        scores = np.maximum(lo - actual, actual - hi) / actual  # relative score
        k = min(len(scores) - 1, int(np.ceil((len(scores) + 1) * (1 - alpha))) - 1)
        return float(np.sort(scores)[max(k, 0)])
    q80 = cqr_q(cal_lo80, cal_hi80, cal.asking_price_pkr.values, 0.20)
    q90 = cqr_q(cal_lo90, cal_hi90, cal.asking_price_pkr.values, 0.10)
    # Mondrian (per-society, flat-aware) conformal with shrinkage to global
    def mondrian(lo, hi, alpha, q_global):
        scores = np.maximum(lo - cal.asking_price_pkr.values,
                            cal.asking_price_pkr.values - hi) / cal.asking_price_pkr.values
        out_loc, out_lt = {}, {}
        keys_loc = cal.locality.values
        keys_lt = (cal.locality + "|" + cal.property_type).values
        for keys, out, min_n, shrink in [(keys_loc, out_loc, 30, 75), (keys_lt, out_lt, 25, 100)]:
            for k in sorted(set(keys)):
                sc = scores[keys == k]
                if len(sc) >= min_n:
                    kk = min(len(sc)-1, int(np.ceil((len(sc)+1)*(1-alpha)))-1)
                    q_loc = float(np.sort(sc)[max(kk,0)])
                    w = len(sc) / (len(sc) + shrink)
                    out[k] = float(w * q_loc + (1-w) * q_global)
        return out_loc, out_lt
    q80_loc, q80_lt = mondrian(cal_lo80, cal_hi80, 0.20, q80)
    q90_loc, q90_lt = mondrian(cal_lo90, cal_hi90, 0.10, q90)
    artifact = {"models": models, "stats": stats, "q80": q80, "q90": q90, "cfg": cfg,
                "q80_by_locality": q80_loc, "q90_by_locality": q90_loc,
                "q80_by_locality_type": q80_lt, "q90_by_locality_type": q90_lt,
                "target": "log_price_per_marla", "adversarial_fixes": "loop1-wired",
                "trained_rows": int(len(train)), "cal_rows": int(len(cal))}
    # validation on untouched test
    pred = np.exp(models["point"].predict(_prep(test, stats))) * test.area_marla.values
    actual = test.asking_price_pkr.values
    ape = np.abs(pred - actual) / actual
    def qvec(q_loc_map, q_lt_map, q_global):
        lt_keys = (test.locality + "|" + test.property_type)
        return np.array([q_lt_map.get(k, q_loc_map.get(loc, q_global))
                         for k, loc in zip(lt_keys, test.locality)])
    lo80, hi80 = band(test, "q10", "q90", .2)
    qv = qvec(q80_loc, q80_lt, q80); lo80 = lo80 * (1 - qv); hi80 = hi80 * (1 + qv)
    lo90, hi90 = band(test, "q05", "q95", .1)
    qv = qvec(q90_loc, q90_lt, q90); lo90 = lo90 * (1 - qv); hi90 = hi90 * (1 + qv)
    # proven-weak segment widening (adversarial_fix.adjust_band multipliers)
    from .adversarial_fix import adjust_band as _adj
    adj80 = [_adj(l, h, p, {"locality": loc, "property_type": t})
             for l, h, p, loc, t in zip(lo80, hi80, pred, test.locality, test.property_type)]
    adj90 = [_adj(l, h, p, {"locality": loc, "property_type": t})
             for l, h, p, loc, t in zip(lo90, hi90, pred, test.locality, test.property_type)]
    lo80 = np.array([a[0] for a in adj80]); hi80 = np.array([a[1] for a in adj80])
    lo90 = np.array([a[0] for a in adj90]); hi90 = np.array([a[1] for a in adj90])
    test = test.assign(pred=pred, ape=ape,
        in80=((actual >= lo80) & (actual <= hi80)).astype(int),
        in90=((actual >= lo90) & (actual <= hi90)).astype(int),
        width90=(hi90 - lo90) / pred)
    rows_map = test.locality.map(stats["rows"]).fillna(0)
    test["density_tier"] = pd.cut(rows_map, [-1, 79, 299, 10**9], labels=["thin", "medium", "dense"])
    def agg(d):
        return {"n": int(len(d)), "mdape_pct": round(float(d.ape.median() * 100), 2),
                "ppe10_pct": round(float((d.ape <= .10).mean() * 100), 1),
                "ppe20_pct": round(float((d.ape <= .20).mean() * 100), 1),
                "bias_pct": round(float(((d.pred - d.asking_price_pkr) / d.asking_price_pkr).mean() * 100), 2),
                "coverage80_pct": round(float(d.in80.mean() * 100), 1),
                "coverage90_pct": round(float(d.in90.mean() * 100), 1),
                "median_band90_width_pct": round(float(d.width90.median() * 100), 1)}
    results = {"split": {"train": int(len(train)), "calibration": int(len(cal)), "test": int(len(test)),
                         "grouped_by": "locality|type|area|bed|bath (near-duplicates never split)"},
               "overall": agg(test),
               "by_density": {str(k): agg(v) for k, v in test.groupby("density_tier", observed=True)},
               "by_type": {str(k): agg(v) for k, v in test.groupby("property_type") if len(v) >= 20},
               "top_localities": {str(k): agg(v) for k, v in test.groupby("locality") if len(v) >= 30},
               "conformal_q80": q80, "conformal_q90": q90,
               "basis": "2018-19 asking prices (CC0), not sold prices, not current prices"}
    return artifact, results

def save_artifact(artifact, root: Path = ROOT):
    (root / "artifacts").mkdir(parents=True, exist_ok=True)
    with open(root / "artifacts" / "propconfidence_model.pkl", "wb") as f: pickle.dump(artifact, f)

def load_artifact(root: Path = ROOT):
    with open(root / "artifacts" / "propconfidence_model.pkl", "rb") as f: return pickle.load(f)


def predict_one(artifact, row: dict) -> dict:
    cfg, stats, models = artifact["cfg"], artifact["stats"], artifact["models"]
    from .adversarial_fix import validate_input, adjust_band, normalize_area
    row, area_err = normalize_area(row)
    if area_err:
        return {"model": "PropConfidence", "estimate_pkr": None,
                "band80_pkr": None, "band90_pkr": None, "confidence": "low",
                "withhold_estimate": True, "withhold_reasons": [area_err],
                "basis": "withheld: area unit not understood (adversarial loop 2 guards)"}
    loc = normalize_locality(row.get("locality", ""))
    typ = str(row.get("property_type", "")).strip().title()
    supported = artifact.get("supported_societies")
    # Guards: unsupported society/type, extreme area/rooms (adversarial loop 1)
    guard_row = {**row, "locality": loc, "property_type": typ}
    if supported:
        ok, withhold, reasons, cap = validate_input(guard_row)
    else:
        ok, withhold, reasons, cap = True, False, [], "high"
        area = row.get("area_marla")
        if isinstance(area, bool) or not isinstance(area, (int, float)) or area != area or area < 1 or area > 100:
            ok, withhold, reasons = False, True, ["area_marla outside training range 1-100"]
        for nm in ("bedrooms", "bathrooms"):
            v = row.get(nm)
            if v is not None and (isinstance(v, bool) or not isinstance(v, (int, float)) or v < 0 or v > 15):
                ok, withhold, reasons = False, True, [f"{nm} outside 0-15"]
        if typ == "Flat": cap = "low"; reasons.append("flat segment coverage below promise")
        if loc in ("Gulberg", "Model Town"):
            if cap == "high": cap = "medium"
            reasons.append("society coverage below promise")
    if withhold:
        return {"model": "PropConfidence", "estimate_pkr": None,
                "band80_pkr": None, "band90_pkr": None, "confidence": "low",
                "withhold_estimate": True, "withhold_reasons": reasons,
                "locality_training_rows": int(stats["rows"].get(loc, 0)),
                "basis": "withheld: outside validated training support (adversarial loop 1 guards)"}
    area = float(row["area_marla"])
    df = pd.DataFrame([{**row, "locality": loc, "property_type": typ}]); X = _prep(df, stats)
    ppm_target = artifact.get("target") == "log_price_per_marla"
    scale = area if ppm_target else 1.0
    point = float(np.exp(models["point"].predict(X)[0])) * scale
    lt_key = f"{loc}|{typ}"
    q80 = artifact.get("q80_by_locality_type", {}).get(lt_key,
          artifact.get("q80_by_locality", {}).get(loc, artifact["q80"]))
    q90 = artifact.get("q90_by_locality_type", {}).get(lt_key,
          artifact.get("q90_by_locality", {}).get(loc, artifact["q90"]))
    lo80 = float(np.exp(models["q10"].predict(X)[0])) * scale * (1 - q80)
    hi80 = float(np.exp(models["q90"].predict(X)[0])) * scale * (1 + q80)
    lo90 = float(np.exp(models["q05"].predict(X)[0])) * scale * (1 - q90)
    hi90 = float(np.exp(models["q95"].predict(X)[0])) * scale * (1 + q90)
    lo80, hi80 = adjust_band(min(lo80, hi80), max(lo80, hi80), point, guard_row)
    lo90, hi90 = adjust_band(min(lo90, hi90), max(lo90, hi90), point, guard_row)
    n = int(stats["rows"].get(loc, 0))
    width = (hi90 - lo90) / point if point else 9
    if n == 0: conf, withhold = "low", True
    elif n < 80 or width > 1.2: conf, withhold = "low", False
    elif n < 300 or width > 0.8: conf, withhold = "medium", False
    else: conf, withhold = "high", False
    order = {"low": 0, "medium": 1, "high": 2}
    if order[cap] < order[conf]: conf = cap
    width_ratio = round(hi90 / lo90, 2) if lo90 > 0 else None
    if width_ratio and width_ratio > 2.5:
        reasons = reasons + [f"90% band is {width_ratio}x wide (low/high); "
                             "useful as a range, not a price"]
    return {"model": "PropConfidence", "estimate_pkr": round(point),
            "band80_pkr": [round(lo80), round(hi80)],
            "band90_pkr": [round(lo90), round(hi90)],
            "band90_width_ratio": width_ratio,
            "confidence": conf, "withhold_estimate": withhold,
            "confidence_reasons": reasons,
            "locality_training_rows": n,
            "basis": "2018-19 asking-price basis; apply a calibrated index factor for current prices, do not present as sold price"}
