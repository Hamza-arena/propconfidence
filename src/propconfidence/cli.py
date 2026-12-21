"""CLI: python -m propconfidence.cli clean|train|predict|serve
Run with PYTHONPATH=src. All paths relative to package root (or
PROPCONFIDENCE_HOME), so the folder can be lifted anywhere unchanged."""
import argparse, json
import pandas as pd
from .core import ROOT, load_config, clean_sale, society_reference, train_and_validate, save_artifact
from .model import PropConfidence

def cmd_clean():
    cfg = load_config()
    sale_raw = pd.read_csv(ROOT / "data/raw/lahore_sale_2018_2019_zameen_cc0.csv")
    rent_raw = pd.read_csv(ROOT / "data/raw/lahore_rent_2018_2019_zameen_cc0.csv")
    sale, quar, report = clean_sale(sale_raw, cfg)
    rent, rent_quar, rent_report = clean_sale(
        rent_raw.rename(columns={"monthly_rent_pkr": "asking_price_pkr"}), cfg)
    (ROOT / "data/clean").mkdir(parents=True, exist_ok=True)
    (ROOT / "data/reference").mkdir(parents=True, exist_ok=True)
    (ROOT / "reports").mkdir(parents=True, exist_ok=True)
    sale.to_csv(ROOT / "data/clean/sale_clean.csv", index=False)
    rent.to_csv(ROOT / "data/clean/rent_clean.csv", index=False)
    quar.to_csv(ROOT / "data/clean/sale_quarantine.csv", index=False)
    society_reference(sale, rent).to_csv(ROOT / "data/reference/societies_lahore.csv", index=False)
    out = {"sale": report, "rent": rent_report}
    (ROOT / "reports/cleaning_report.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1)); return out

def cmd_train():
    cfg = load_config()
    sale = pd.read_csv(ROOT / "data/clean/sale_clean.csv")
    artifact, results = train_and_validate(sale, cfg)
    save_artifact(artifact)
    (ROOT / "reports/validation.json").write_text(json.dumps(results, indent=1))
    o = results["overall"]
    md = f"""# PropConfidence — Validation Results

Grouped holdout (near-duplicates never split): train {results['split']['train']},
calibration {results['split']['calibration']}, test {results['split']['test']}.
Basis: {results['basis']}.

| Metric | Result |
|---|---|
| MdAPE (median error) | {o['mdape_pct']}% |
| PPE10 (within ±10%) | {o['ppe10_pct']}% |
| PPE20 (within ±20%) | {o['ppe20_pct']}% |
| Bias | {o['bias_pct']}% |
| 80% band coverage (promise 80) | {o['coverage80_pct']}% |
| 90% band coverage (promise 90) | {o['coverage90_pct']}% |
| Median 90% band width | {o['median_band90_width_pct']}% of estimate |

By density: {json.dumps(results['by_density'])}
By type: {json.dumps(results['by_type'])}
Top localities: {json.dumps(results['top_localities'])}
"""
    (ROOT / "reports/VALIDATION.md").write_text(md)
    print(md); return results

def cmd_predict(args):
    row = {"locality": args.locality, "property_type": args.type,
           "area_marla": args.area, "bedrooms": args.beds, "bathrooms": args.baths}
    print(json.dumps(PropConfidence.load().predict(row), indent=1))

def cmd_serve(args):
    from http.server import BaseHTTPRequestHandler, HTTPServer
    model = PropConfidence.load()
    class H(BaseHTTPRequestHandler):
        def do_POST(self):
            n = int(self.headers.get("Content-Length", 0))
            row = json.loads(self.rfile.read(n) or b"{}")
            body = json.dumps(model.predict(row)).encode()
            self.send_response(200); self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
        def log_message(self, *a): pass
    print(f"PropConfidence serving on http://127.0.0.1:{args.port}/predict (POST JSON)")
    HTTPServer(("127.0.0.1", args.port), H).serve_forever()

def main():
    p = argparse.ArgumentParser(prog="propconfidence")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("clean"); sub.add_parser("train")
    pp = sub.add_parser("predict"); pp.add_argument("--locality", required=True)
    pp.add_argument("--type", default="House"); pp.add_argument("--area", type=float, required=True)
    pp.add_argument("--beds", type=float, default=0); pp.add_argument("--baths", type=float, default=0)
    ps = sub.add_parser("serve"); ps.add_argument("--port", type=int, default=5099)
    args = p.parse_args()
    {"clean": lambda: cmd_clean(), "train": lambda: cmd_train(),
     "predict": lambda: cmd_predict(args), "serve": lambda: cmd_serve(args)}[args.cmd]()

if __name__ == "__main__":
    main()
