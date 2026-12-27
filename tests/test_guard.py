#!/usr/bin/env python3
"""WaTemplateGuard test suite — stdlib unittest, no network.

Run: python3 -m unittest discover -s tests -v
"""

import glob
import json
import os
import subprocess
import sys
import unittest
from decimal import Decimal

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from wa_template_guard import (RATE_CARD, bsp_comparison, check_template,
                               cost, indian_format, messages_for_budget,
                               normalize_template, rate_freshness_line,
                               send_plan, simulate_window,
                               suggest_clean_body)  # noqa: E402
from wa_template_guard.mcp_server import handle  # noqa: E402


class TestGateSamples(unittest.TestCase):
    """The original proof gate, extended: every sample's verdict must match
    its expected label (violation = HIGH RISK, clean = not HIGH RISK)."""

    def test_all_samples(self):
        files = sorted(glob.glob(os.path.join(ROOT, "samples", "*.json")))
        self.assertGreaterEqual(len(files), 26)
        caught = clean_ok = violations = cleans = 0
        for path in files:
            with open(path, encoding="utf-8") as fh:
                tpl = json.load(fh)
            r = check_template(tpl)
            flagged = r["verdict"] == "HIGH RISK"
            if tpl["expected"] == "violation":
                violations += 1
                caught += flagged
                self.assertTrue(flagged, f"{tpl['name']} should be HIGH RISK")
            else:
                cleans += 1
                clean_ok += not flagged
                self.assertFalse(flagged,
                                 f"{tpl['name']} false positive")
        # Original gate numbers must still hold on the first 20 samples.
        self.assertGreaterEqual(caught, 8)
        print(f"\nGate: {caught}/{violations} violations caught, "
              f"{clean_ok}/{cleans} clean passed, "
              f"{cleans - clean_ok} false positives")


class TestCost(unittest.TestCase):
    def test_hand_computed(self):
        checks = [
            (1000, "marketing", "863.10", "1018.46"),
            (1000, "utility", "115.00", "135.70"),
            (10000, "marketing", "8631.00", "10184.58"),
            (10000, "utility", "1150.00", "1357.00"),
            (100000, "marketing", "86310.00", "101845.80"),
            (100000, "utility", "11500.00", "13570.00"),
            (5000, "service", "460.00", "542.80"),
            (500, "service", "0.0000", "0.00"),  # within free 1,000
        ]
        for count, cat, base, total in checks:
            c = cost(count, cat)
            self.assertEqual(c["base"], Decimal(base), (count, cat))
            self.assertEqual(c["total"], Decimal(total), (count, cat))

    def test_bsp_fee(self):
        c = cost(10000, "utility", Decimal("0.05"))
        self.assertEqual(c["base"], Decimal("1650.0000"))
        self.assertEqual(c["total"], Decimal("1947.00"))

    def test_budget_reverse(self):
        n = messages_for_budget(Decimal("13570"), "utility")
        self.assertEqual(n, 100000)
        self.assertLessEqual(cost(n, "utility")["total"], Decimal("13570"))
        self.assertGreater(cost(n + 1, "utility")["total"], Decimal("13570"))

    def test_indian_format(self):
        self.assertEqual(indian_format(Decimal("101845.80")), "₹1,01,845.80")
        self.assertEqual(indian_format(Decimal("1357")), "₹1,357.00")
        self.assertEqual(indian_format(Decimal("12345678.9")),
                         "₹1,23,45,678.90")

    def test_bad_inputs(self):
        with self.assertRaises(ValueError):
            cost(10, "promo")
        with self.assertRaises(ValueError):
            cost(-1, "utility")


class TestFormats(unittest.TestCase):
    def test_meta_components(self):
        tpl = {"name": "order_update", "category": "UTILITY",
               "language": "en",
               "components": [
                   {"type": "HEADER", "format": "TEXT", "text": "Update"},
                   {"type": "BODY",
                    "text": "Hi {{1}}, your order {{2}} is shipped.",
                    "example": {"body_text": [["Asha", "ORD-1"]]}},
                   {"type": "BUTTONS", "buttons": [
                       {"type": "URL", "text": "Track",
                        "url": "https://example.com/{{1}}"}]}]}
        t = normalize_template(tpl)
        self.assertEqual(t["source_format"], "meta-components")
        self.assertEqual(t["category"], "utility")
        self.assertEqual(check_template(tpl)["verdict"], "OK")

    def test_missing_samples_flagged(self):
        tpl = {"name": "x_update", "category": "UTILITY", "language": "en",
               "components": [{"type": "BODY",
                               "text": "Hi {{1}}, your order is shipped."}]}
        msgs = [f["message"] for f in check_template(tpl)["findings"]]
        self.assertTrue(any("sample" in m.lower() for m in msgs))

    def test_variable_gap_and_mixing(self):
        r = check_template({"name": "a", "category": "utility",
                            "body": "Hi {{1}}, order {{3}} shipped."})
        self.assertTrue(any("sequential" in f["message"]
                            for f in r["findings"]))
        r = check_template({"name": "a", "category": "utility",
                            "body": "Hi {{name}}, order {{2}} shipped."})
        self.assertTrue(any("Mixing" in f["message"]
                            for f in r["findings"]))

    def test_auth_rules(self):
        r = check_template({"name": "otp", "category": "authentication",
                            "body": "Your code is ready, visit www.x.com"})
        self.assertEqual(r["verdict"], "HIGH RISK")

    def test_suggest_clean_body(self):
        body = ("Hi {{1}}, your order is confirmed. "
                "Jaldi karo, sirf aaj 50% off!")
        self.assertEqual(suggest_clean_body(body),
                         "Hi {{1}}, your order is confirmed.")


class TestWindowAndPlan(unittest.TestCase):
    def test_window_open_closed_optout(self):
        self.assertTrue(simulate_window(2)["can_send_freeform"])
        w = simulate_window(30)
        self.assertFalse(w["can_send_freeform"])
        self.assertTrue(w["can_send_template"])
        self.assertFalse(simulate_window(2, opted_in=False)
                         ["can_send_template"])

    def test_send_plan_costs(self):
        plan = send_plan(50000, "utility", hours_since_user_message=30)
        self.assertEqual(plan["cost"]["total"], Decimal("6785.00"))
        self.assertEqual(plan["alternative_cost"]["total"],
                         Decimal("50922.90"))


class TestMCP(unittest.TestCase):
    def test_initialize_and_tools(self):
        r = handle({"jsonrpc": "2.0", "id": 1, "method": "initialize"})
        self.assertEqual(r["result"]["serverInfo"]["name"],
                         "wa-template-guard")
        r = handle({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        names = [t["name"] for t in r["result"]["tools"]]
        self.assertEqual(names, ["check_template", "estimate_cost",
                                 "simulate_window"])

    def test_tool_call(self):
        r = handle({"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                    "params": {"name": "estimate_cost",
                               "arguments": {"count": 100000,
                                             "category": "marketing"}}})
        payload = json.loads(r["result"]["content"][0]["text"])
        self.assertEqual(payload["total"], "101845.80")
        self.assertFalse(r["result"]["isError"])


class TestCLI(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, "-m", "wa_template_guard", *args],
            cwd=ROOT, capture_output=True, text=True, timeout=30)

    def test_check_exit_codes(self):
        bad = self.run_cli("check", "samples/13_hinglish_jaldi.json")
        self.assertEqual(bad.returncode, 1)
        self.assertIn("HIGH RISK", bad.stdout)
        good = self.run_cli("check", "samples/01_order_shipped.json")
        self.assertEqual(good.returncode, 0)

    def test_cost_and_window_and_plan(self):
        r = self.run_cli("cost", "--count", "100000",
                         "--category", "marketing")
        self.assertIn("₹1,01,845.80", r.stdout)
        r = self.run_cli("cost", "--mix", "utility=20000,marketing=5000")
        self.assertIn("TOTAL", r.stdout)
        r = self.run_cli("window", "--hours", "30")
        self.assertIn("CLOSED", r.stdout)
        r = self.run_cli("plan", "--count", "50000", "--hours", "30")
        self.assertIn("₹6,785.00", r.stdout)
        r = self.run_cli("check", "--text",
                         "Namaste {{1}}, jaldi karo sirf aaj 50% off!",
                         "--category", "utility")
        self.assertEqual(r.returncode, 1)
        r = self.run_cli("cost", "--category", "marketing",
                         "--bsp-price", "1.20")
        self.assertIn("₹39,754.20", r.stdout)
        self.assertIn("next check", r.stdout)
        r = self.run_cli("cost", "--category", "utility",
                         "--bsp-markup", "40")
        self.assertIn("₹2,714.00", r.stdout)

    def test_batch_json(self):
        r = self.run_cli("check", "samples", "--json")
        data = json.loads(r.stdout)
        self.assertGreaterEqual(len(data), 26)


class TestBSPComparison(unittest.TestCase):
    def test_bsp_price_hand_computed(self):
        # Marketing: Meta 0.8631 vs BSP 1.20 -> 39.0% markup.
        cmp = bsp_comparison("marketing", bsp_price=Decimal("1.20"))
        self.assertEqual(cmp["markup_pct"], Decimal("39.0"))
        rows = {r["count"]: r for r in cmp["rows"]}
        self.assertEqual(rows[10000]["meta_total"], Decimal("10184.58"))
        self.assertEqual(rows[10000]["bsp_total"], Decimal("14160.00"))
        self.assertEqual(rows[10000]["overpay"], Decimal("3975.42"))
        self.assertEqual(rows[100000]["overpay"], Decimal("39754.20"))

    def test_bsp_markup_pct(self):
        cmp = bsp_comparison("utility", markup_pct=40)
        self.assertEqual(cmp["bsp_rate"], Decimal("0.1610"))
        rows = {r["count"]: r for r in cmp["rows"]}
        self.assertEqual(rows[50000]["bsp_total"], Decimal("9499.00"))
        self.assertEqual(rows[50000]["overpay"], Decimal("2714.00"))

    def test_bsp_at_or_below_meta_is_honest(self):
        cmp = bsp_comparison("utility", bsp_price=Decimal("0.115"))
        self.assertTrue(all(r["overpay"] == 0 for r in cmp["rows"]))
        cmp = bsp_comparison("utility", bsp_price=Decimal("0.10"))
        self.assertTrue(all(r["overpay"] < 0 for r in cmp["rows"]))

    def test_bsp_bad_inputs(self):
        with self.assertRaises(ValueError):
            bsp_comparison("utility")  # neither given
        with self.assertRaises(ValueError):
            bsp_comparison("utility", bsp_price=Decimal("0.2"),
                           markup_pct=40)  # both given
        with self.assertRaises(ValueError):
            bsp_comparison("promo", bsp_price=Decimal("0.2"))


class TestRateCard(unittest.TestCase):
    def test_rate_card_metadata(self):
        self.assertEqual(RATE_CARD["rates"]["marketing"], "0.8631")
        self.assertEqual(RATE_CARD["rates"]["utility"], "0.115")
        for key in ("effective_date", "verified_on", "next_check_date",
                    "source", "source_url"):
            self.assertIn(key, RATE_CARD)
        line = rate_freshness_line()
        self.assertIn("verified", line)
        self.assertIn("next check", line)
        self.assertIn("Verify", line)


if __name__ == "__main__":
    unittest.main()
