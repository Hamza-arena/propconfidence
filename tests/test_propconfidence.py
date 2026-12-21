import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from propconfidence import PropConfidence
from propconfidence.core import ROOT, normalize_locality

def test_predict_known_locality():
    r = PropConfidence.load().predict({"locality":"DHA Defence","property_type":"House","area_marla":10,"bedrooms":5,"bathrooms":5})
    assert r["estimate_pkr"] > 0
    assert r["band90_pkr"][0] < r["estimate_pkr"] < r["band90_pkr"][1]
    assert r["confidence"] in {"high","medium","low"}

def test_unknown_locality_withholds():
    r = PropConfidence.load().predict({"locality":"Nowhereabad","property_type":"House","area_marla":5,"bedrooms":3,"bathrooms":2})
    assert r["withhold_estimate"] is True and r["confidence"] == "low"

def test_normalize():
    assert normalize_locality("  dha   defence ") == "DHA Defence"

def test_validation_coverage_honest():
    v = json.loads((ROOT/"reports/validation.json").read_text())
    assert 75 <= v["overall"]["coverage80_pct"] <= 86
    assert 84 <= v["overall"]["coverage90_pct"] <= 95

def test_8societies_2026_predict():
    from propconfidence.model import PropConfidence8Societies2026
    r = PropConfidence8Societies2026.load().predict({"locality":"DHA Phase 6","property_type":"House","area_marla":10,"bedrooms":5,"bathrooms":5})
    # phase variant not normalized by core -> unsupported is acceptable only if withhold; DHA Defence must work
    r2 = PropConfidence8Societies2026.load().predict({"locality":"DHA Defence","property_type":"House","area_marla":10,"bedrooms":5,"bathrooms":5})
    assert r2["society_supported"] is True
    assert r2["estimate_2026_pkr"] > r2["base_estimate_pkr_2018_19"]
    assert r2["band90_2026_pkr"][0] < r2["estimate_2026_pkr"] < r2["band90_2026_pkr"][1]
    assert 1.2 < r2["calibration_factor_2026"] < 2.8

def test_8societies_unsupported_withholds():
    from propconfidence.model import PropConfidence8Societies2026
    r = PropConfidence8Societies2026.load().predict({"locality":"Samanabad","property_type":"House","area_marla":5,"bedrooms":3,"bathrooms":2})
    assert r["society_supported"] is False and r["estimate_2026_pkr"] is None

def test_8societies_guards_wired():
    from propconfidence.model import PropConfidence8Societies2026
    m = PropConfidence8Societies2026.load()
    plot = m.predict({"locality":"DHA Defence","property_type":"Plot","area_marla":10})
    assert plot["withhold_estimate"] is True and plot["estimate_2026_pkr"] is None
    flat = m.predict({"locality":"Gulberg","property_type":"Flat","area_marla":5,"bedrooms":2,"bathrooms":2})
    assert flat["confidence"] == "low" and flat["estimate_2026_pkr"] > 0
    extreme = m.predict({"locality":"DHA Defence","property_type":"House","area_marla":10000,"bedrooms":5,"bathrooms":5})
    assert extreme["withhold_estimate"] is True

def test_loop2_name_variants_withhold():
    from propconfidence.model import PropConfidence8Societies2026
    m = PropConfidence8Societies2026.load()
    for loc in ["DHA 11 Rahbar","Model Town Extension","Gulberg Greens",
                "Bahria Town Karachi","Bahria Orchard","DHA Rahbar"]:
        r = m.predict({"locality":loc,"property_type":"House","area_marla":10,"bedrooms":5,"bathrooms":5})
        assert r["estimate_2026_pkr"] is None and r["withhold_estimate"] is True, loc

def test_loop2_area_units():
    from propconfidence.model import PropConfidence8Societies2026
    m = PropConfidence8Societies2026.load()
    sqft = m.predict({"locality":"DHA Defence","property_type":"House","area_value":2250,"area_unit":"sqft","bedrooms":5,"bathrooms":5})
    marla = m.predict({"locality":"DHA Defence","property_type":"House","area_marla":10,"bedrooms":5,"bathrooms":5})
    assert sqft["estimate_2026_pkr"] == marla["estimate_2026_pkr"]
    kanal = m.predict({"locality":"DHA Defence","property_type":"House","area_value":1,"area_unit":"kanal","bedrooms":5,"bathrooms":5})
    assert kanal["estimate_2026_pkr"] > marla["estimate_2026_pkr"]
    bad = m.predict({"locality":"DHA Defence","property_type":"House","area_marla":10,"area_unit":"acre","bedrooms":5,"bathrooms":5})
    assert bad["withhold_estimate"] is True and bad["estimate_2026_pkr"] is None

def test_loop2_bool_and_rooms_guards():
    from propconfidence.model import PropConfidence8Societies2026
    m = PropConfidence8Societies2026.load()
    b = m.predict({"locality":"DHA Defence","property_type":"House","area_marla":True,"bedrooms":5,"bathrooms":5})
    assert b["withhold_estimate"] is True
    r = m.predict({"locality":"DHA Defence","property_type":"House","area_marla":10,"bedrooms":15,"bathrooms":15})
    assert r["confidence"] == "low"

def test_loop2_calibration_correction_and_flat_warning():
    from propconfidence.model import PropConfidence8Societies2026
    m = PropConfidence8Societies2026.load()
    r = m.predict({"locality":"DHA Defence","property_type":"House","area_marla":10,"bedrooms":5,"bathrooms":5})
    assert r["calibration_leakage_correction"] > 1.09
    assert 2.15 < r["calibration_factor_2026"] < 2.23
    assert r["band90_width_ratio"] > 1
    f = m.predict({"locality":"Gulberg","property_type":"Flat","area_marla":5,"bedrooms":2,"bathrooms":2})
    assert "calibration_type_warning" in f and f["confidence"] == "low"
