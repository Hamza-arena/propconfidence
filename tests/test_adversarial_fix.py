import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"src"))
from propconfidence.adversarial_fix import validate_input, adjust_band

def test_plot_withheld():
    ok,w,r,c = validate_input({"locality":"DHA Defence","property_type":"Plot","area_marla":10})
    assert not ok and w
def test_extreme_area_rejected_and_flagged():
    assert validate_input({"locality":"DHA Defence","property_type":"House","area_marla":10000})[1]
    ok,w,r,c = validate_input({"locality":"DHA Defence","property_type":"House","area_marla":80,"bedrooms":5,"bathrooms":5})
    assert ok and c=="low"
def test_flat_low_and_band_widens():
    ok,w,r,c = validate_input({"locality":"Gulberg","property_type":"Flat","area_marla":5,"bedrooms":2,"bathrooms":2})
    assert ok and c=="low"
    lo,hi = adjust_band(80,120,100,{"locality":"Gulberg","property_type":"Flat"})
    assert lo<80 and hi>120
def test_unsupported_society():
    assert validate_input({"locality":"Samanabad","property_type":"House","area_marla":5})[1]
