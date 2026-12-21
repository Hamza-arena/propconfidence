"""Adversarial-loop fixes (standalone, stdlib only).

Written after reports/ADVERSARIAL-LOOP-1.md. Does not import the existing
model code; wire `validate_input`/`adjust_band` into predict when the
package code is cleared to run/edit. Rules come from measured segment
failures: Flat cov80 71.6%, Gulberg cov80 73.3%, Model Town cov80 79.3%
(fixed replication), extreme areas and unsupported types unguarded.
"""
SOCIETIES = {"DHA Defence","Bahria Town","Johar Town","Gulberg","Model Town",
             "Cantt","Wapda Town","Allama Iqbal Town"}
TYPES = {"House","Flat"}
# log-band widening multipliers by proven weak segment
WIDEN = {"Flat": 1.20, "Gulberg": 1.15, "Model Town": 1.10}

def _is_number(v):
    # bool is a subclass of int: True must not pass as area=1 (loop-2 attack)
    return isinstance(v,(int,float)) and not isinstance(v,bool) and v == v

AREA_UNITS = {"marla":1.0, "kanal":20.0, "sqft":1/225, "sq_ft":1/225,
              "square_feet":1/225, "sqyd":1/25, "sq_yd":1/25, "square_yards":1/25}

def normalize_area(row):
    """Return (row_with_area_marla, error_or_None).

    Loop-2 unit trap: 1 kanal entered as area_marla=1 underestimates ~20x.
    Accept area_unit (marla/kanal/sqft/sqyd) with area_value or area_marla;
    unknown unit is an error, never silently ignored.
    """
    unit = row.get("area_unit")
    if unit is None:
        return row, None
    u = str(unit).strip().lower().replace(" ","_")
    if u not in AREA_UNITS:
        return row, f"unknown area_unit {unit!r}; use marla/kanal/sqft/sqyd"
    val = row.get("area_value", row.get("area_marla"))
    if not _is_number(val):
        return row, "area value missing or not a number"
    out = dict(row); out["area_marla"] = float(val) * AREA_UNITS[u]
    out["area_unit_converted_from"] = u
    return out, None

def validate_input(row):
    """Return (ok, withhold, reasons, confidence_cap)."""
    reasons = []
    loc, typ = row.get("locality"), row.get("property_type")
    area, beds, baths = row.get("area_marla"), row.get("bedrooms"), row.get("bathrooms")
    if loc not in SOCIETIES:
        return False, True, ["unsupported society"], "low"
    if typ not in TYPES:
        return False, True, [f"unsupported property_type {typ!r} (no training data)"], "low"
    if not _is_number(area) or area < 1 or area > 100:
        return False, True, ["area_marla outside training range 1-100"], "low"
    for name,v in (("bedrooms",beds),("bathrooms",baths)):
        if v is not None and (not _is_number(v) or v < 0 or v > 15):
            return False, True, [f"{name} outside 0-15"], "low"
    cap = "high"
    if typ == "Flat": cap = "low"; reasons.append("flat segment coverage below promise")
    if loc in ("Gulberg","Model Town"):
        if cap == "high": cap = "medium"
        reasons.append("society coverage below promise")
    if area < 3 or area > 60: cap = "low"; reasons.append("extreme area, thin training data")
    # Loop-2: training max is 11 beds / 12 baths; beyond that is extrapolation
    if (_is_number(beds) and beds > 11) or (_is_number(baths) and baths > 12):
        cap = "low"; reasons.append("rooms beyond training maximum (11 beds/12 baths)")
    if _is_number(beds) and _is_number(baths) and (beds+baths)/area > 1.5:
        cap = "low"; reasons.append("rooms per marla implausibly dense vs training data")
    if not beds or not baths: reasons.append("missing rooms data")
    return True, False, reasons, cap

def adjust_band(lo, hi, estimate, row):
    """Widen band around estimate for proven weak segments."""
    import math
    m = 1.0
    if row.get("property_type") == "Flat": m *= WIDEN["Flat"]
    if row.get("locality") in WIDEN: m *= WIDEN[row["locality"]]
    if m == 1.0: return lo, hi
    c = math.log(estimate)
    return math.exp(c-(c-math.log(lo))*m), math.exp(c+(math.log(hi)-c)*m)
