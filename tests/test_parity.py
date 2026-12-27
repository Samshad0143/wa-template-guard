#!/usr/bin/env python3
"""Python <-> web checker parity test.

Extracts the exact JS core shipped in web/index.html, runs it in Node
against every sample template plus cost/BSP cases, and compares
verdict, risk, promo score and money totals with the Python core.
If someone edits rules in one place only, this test fails.

Run: python3 -m unittest tests.test_parity -v   (needs node on PATH)
"""

import glob
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from decimal import Decimal

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from wa_template_guard import (bsp_comparison, check_template, cost,  # noqa: E402
                               normalize_template)

HARNESS = """
const fs = require("fs");
const input = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
const out = {templates: [], costs: [], bsp: []};
for (const tpl of input.templates) {
  const r = checkTemplate(tpl);
  out.templates.push({name: r.name, verdict: r.verdict, risk: r.risk,
                      promo_score: r.promo_score});
}
for (const c of input.costs) {
  const r = costCalc(c.count, c.category, c.bsp_fee || 0);
  out.costs.push({total: r.total, base: r.base, gst: r.gst});
}
for (const b of input.bsp) {
  const r = bspComparison(b.category, b.bsp_price, b.markup_pct);
  out.bsp.push({bsp_rate: r.bsp_rate, markup_pct: r.markup_pct,
                rows: r.rows});
}
process.stdout.write(JSON.stringify(out));
"""


def extract_js(html: str) -> str:
    parts = []
    for script_id in ("guard-data", "guard-core"):
        m = re.search(
            rf'<script id="{script_id}">(.*?)</script>', html, re.S)
        if not m:
            raise AssertionError(f"script#{script_id} not found in page")
        parts.append(m.group(1))
    return "\n".join(parts)


@unittest.skipUnless(shutil.which("node"), "node not on PATH")
class TestWebParity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(os.path.join(ROOT, "web", "index.html"),
                  encoding="utf-8") as fh:
            cls.js = extract_js(fh.read())

    def run_js(self, payload):
        with tempfile.TemporaryDirectory() as tmp:
            js_path = os.path.join(tmp, "guard.js")
            in_path = os.path.join(tmp, "input.json")
            with open(js_path, "w", encoding="utf-8") as fh:
                fh.write(self.js + "\n" + HARNESS)
            with open(in_path, "w", encoding="utf-8") as fh:
                json.dump(payload, fh)
            proc = subprocess.run(["node", js_path, in_path],
                                  capture_output=True, text=True,
                                  timeout=60)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            return json.loads(proc.stdout)

    def test_samples_verdict_risk_parity(self):
        templates, expected = [], []
        for path in sorted(glob.glob(os.path.join(ROOT, "samples",
                                                  "*.json"))):
            with open(path, encoding="utf-8") as fh:
                tpl = json.load(fh)
            n = normalize_template(tpl)
            templates.append({
                "name": n["name"], "category": n["category"],
                "header": n["header"], "body": n["body"],
                "footer": n["footer"], "buttons": n["buttons"]})
            expected.append(check_template(tpl))
        got = self.run_js({"templates": templates, "costs": [],
                           "bsp": []})["templates"]
        self.assertEqual(len(got), len(expected))
        for exp, act in zip(expected, got):
            self.assertEqual(act["verdict"], exp["verdict"], exp["name"])
            self.assertEqual(act["risk"], exp["risk"], exp["name"])
            self.assertEqual(act["promo_score"], exp["promo_score"],
                             exp["name"])
        print(f"\nParity: {len(got)}/{len(got)} samples identical "
              "(verdict + risk + promo score)")

    def test_cost_and_bsp_parity(self):
        cost_cases = [
            {"count": 1000, "category": "marketing"},
            {"count": 50000, "category": "utility"},
            {"count": 100000, "category": "marketing"},
            {"count": 5000, "category": "service"},
            {"count": 10000, "category": "utility", "bsp_fee": 0.05},
        ]
        bsp_cases = [
            {"category": "marketing", "bsp_price": 1.20,
             "markup_pct": None},
            {"category": "utility", "bsp_price": None, "markup_pct": 40},
            {"category": "utility", "bsp_price": 0.20,
             "markup_pct": None},
        ]
        got = self.run_js({"templates": [], "costs": cost_cases,
                           "bsp": bsp_cases})
        for case, act in zip(cost_cases, got["costs"]):
            exp = cost(case["count"], case["category"],
                       Decimal(str(case.get("bsp_fee", 0))))
            self.assertAlmostEqual(act["total"], float(exp["total"]),
                                   places=2, msg=str(case))
            self.assertAlmostEqual(act["gst"], float(exp["gst"]),
                                   places=2, msg=str(case))
        for case, act in zip(bsp_cases, got["bsp"]):
            exp = bsp_comparison(
                case["category"],
                bsp_price=(Decimal(str(case["bsp_price"]))
                           if case["bsp_price"] is not None else None),
                markup_pct=case["markup_pct"])
            self.assertAlmostEqual(act["bsp_rate"],
                                   float(exp["bsp_rate"]), places=4)
            self.assertAlmostEqual(act["markup_pct"],
                                   float(exp["markup_pct"]), places=1)
            for exp_row, act_row in zip(exp["rows"], act["rows"]):
                self.assertAlmostEqual(act_row["meta_total"],
                                       float(exp_row["meta_total"]),
                                       places=2)
                self.assertAlmostEqual(act_row["bsp_total"],
                                       float(exp_row["bsp_total"]),
                                       places=2)
                self.assertAlmostEqual(act_row["overpay"],
                                       float(exp_row["overpay"]),
                                       places=2)


if __name__ == "__main__":
    unittest.main()
