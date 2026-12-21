from pathlib import Path
from .core import ROOT, load_artifact, predict_one
class PropConfidence:
    """Portable API: PropConfidence.load().predict({...})"""
    def __init__(self, artifact): self._a = artifact
    @classmethod
    def load(cls, root=None): return cls(load_artifact(Path(root) if root else ROOT))
    def predict(self, row: dict) -> dict: return predict_one(self._a, row)

import pickle as _pickle

# Adversarial loop 2: snapshot rows that key-match base listings (same
# society/type/area/beds/price) biased calibration ratios toward 1.
# Talha 420/3120 rows and Graana 103/1870 rows overlapped base; excluding
# them raises factors by these multipliers (see reports/ADVERSARIAL-LOOP-2.md).
CALIBRATION_LEAKAGE_CORRECTION = {
    "DHA Defence": 1.0927, "Bahria Town": 1.0118, "Johar Town": 1.0067,
    "Gulberg": 0.9958, "Model Town": 1.0401, "Cantt": 1.0050,
    "Wapda Town": 1.0082, "Allama Iqbal Town": 1.0450,
}
# Areas excluded from training data must not resolve into a supported
# society at predict time (loop-2 name-variant attack).
EXCLUDED_AREA_MARKERS = ("bahria orchard", "dha rahbar", "dha 11",
                         "model town extension", "gulberg greens",
                         "bahria enclave", "karachi", "islamabad")

class PropConfidence8Societies2026:
    """Limited task: 8 Lahore societies, base estimate + 2026 calibrated estimate."""
    def __init__(self, artifact): self._a = artifact
    @classmethod
    def load(cls, root=None):
        r = Path(root) if root else ROOT
        with open(r/"artifacts/propconfidence_8societies_model.pkl","rb") as f:
            return cls(_pickle.load(f))
    def predict(self, row: dict) -> dict:
        from .core import normalize_locality
        import re as _re
        raw = str(row.get("locality","")).lower()
        loc = normalize_locality(row.get("locality",""))
        if not any(m in raw for m in EXCLUDED_AREA_MARKERS):
            for pat, name in [(r"\bdha\b","DHA Defence"),("bahria town","Bahria Town"),
                              ("johar town","Johar Town"),(r"\bgulberg\b","Gulberg"),
                              ("model town","Model Town"),(r"\bcantt\b|cantonment","Cantt"),
                              ("wapda town","Wapda Town"),("iqbal town","Allama Iqbal Town")]:
                if _re.search(pat, raw): loc = name; break
        base = predict_one(self._a, {**row, "locality": loc})
        if base.get("estimate_pkr") is None:
            return {**base, "society_supported": loc in self._a.get("supported_societies", []),
                    "estimate_2026_pkr": None, "band90_2026_pkr": None,
                    "basis_2026": "withheld by adversarial-loop guards; no 2026 estimate"}
        cal = self._a.get("calibration_2026",{}).get(loc)
        if cal is None:
            return {**base, "society_supported": False, "estimate_2026_pkr": None,
                    "basis_2026": "society not in limited 8-society model; withhold 2026 estimate",
                    "withhold_estimate": True}
        corr = CALIBRATION_LEAKAGE_CORRECTION.get(loc, 1.0)
        f = cal["factor_2026_central"] * corr
        flo, fhi = cal["factor_2026_low"] * corr, cal["factor_2026_high"] * corr
        extra = {}
        if str(row.get("property_type","")).strip().title() == "Flat":
            # Loop-2: flat snapshot ratios differ from house (DHA flat 2.27-2.39
            # vs house 1.78-1.94; Gulberg flat 2.62). No flat factor is fitted
            # (thin data), so widen the factor range and say so.
            flo, fhi = flo * 0.90, fhi * 1.10
            extra["calibration_type_warning"] = (
                "2026 factor is house-derived; flat ratios differ in snapshots "
                "and flat data is thin, factor range widened +-10%")
        return {**base, **extra, "society_supported": True,
                "base_estimate_pkr_2018_19": base["estimate_pkr"],
                "estimate_2026_pkr": round(base["estimate_pkr"]*f),
                "band90_2026_pkr": [round(base["band90_pkr"][0]*flo), round(base["band90_pkr"][1]*fhi)],
                "calibration_factor_2026": round(f, 3),
                "calibration_factor_range": [round(flo, 3), round(fhi, 3)],
                "calibration_leakage_correction": corr,
                "calibration_uncertainty_pct": cal["uncertainty_pct"],
                "basis_2026": "2026 scenario: 2018-19 asking base x society factor from ~2023/~2024-25 snapshots (overlap-leakage corrected, loop 2) + damped CPI; asking basis, not sold, not exact"}
