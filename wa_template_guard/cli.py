"""WaTemplateGuard CLI.

  check <file.json> | check --text "..." --category utility
  check <folder>            batch-check every .json in a folder
  cost --count 50000 [--category utility] [--bsp-fee 0.05] [--budget 10000]
  cost --category marketing --bsp-price 1.20   (Meta vs your BSP overpay)
  cost --category utility --bsp-markup 40      (same, by markup %)
  window --hours 30 --category utility [--no-opt-in]
  plan --count 50000 --category utility --hours 30

Exit codes: 0 = OK/CHECK, 1 = HIGH RISK found, 2 = usage/input error.
Analysis only — never sends a message, no network, no API keys.
"""

from __future__ import annotations

import argparse
import glob
import json
import os
import sys
from decimal import Decimal, InvalidOperation

from .core import (RATE_CARD_DATE, bsp_comparison, check_template, cost,
                   indian_format, messages_for_budget,
                   rate_freshness_line, send_plan, simulate_window)


def _decimal(text):
    try:
        return Decimal(str(text))
    except InvalidOperation:
        raise argparse.ArgumentTypeError(f"not a number: {text!r}")


def print_cost_table(count, claimed, bsp_fee=Decimal("0")):
    print(f"\n  Cost for {count:,} delivered messages to India "
          f"(Meta INR card eff. {RATE_CARD_DATE}, +18% GST"
          + (f", BSP fee ₹{bsp_fee}/msg" if bsp_fee else "") + "):")
    for cat in ("utility", "marketing"):
        c = cost(count, cat, bsp_fee)
        tag = "  ← you claimed this" if cat == claimed else ""
        if cat == "marketing" and claimed == "utility":
            tag = "  ← if Meta reclassifies it"
        print(f"    {cat:<10} {indian_format(c['base'])} + GST "
              f"{indian_format(c['gst'])} = {indian_format(c['total'])}{tag}")
    u, m = cost(count, "utility", bsp_fee), cost(count, "marketing", bsp_fee)
    if u["total"] > 0:
        ratio = (m["total"] / u["total"]).quantize(Decimal("0.1"))
        print(f"    Difference: {indian_format(m['total'] - u['total'])} "
              f"extra — marketing is {ratio}x the utility price.")
    print(f"    {rate_freshness_line()}")


def print_bsp_comparison(category, bsp_price=None, markup_pct=None):
    """Meta base vs your BSP's price — your number, our arithmetic.

    No BSP is named: enter the per-message price from your own invoice.
    """
    cmp = bsp_comparison(category, bsp_price=bsp_price,
                         markup_pct=markup_pct)
    print(f"\n  BSP markup check [{category}]: Meta charges "
          f"₹{cmp['meta_rate']}/msg; your BSP charges "
          f"₹{cmp['bsp_rate']}/msg "
          f"({cmp['markup_pct']}% over Meta, before GST).")
    print(f"    {'messages':>10}  {'Meta direct':>14}  "
          f"{'via your BSP':>14}  {'extra you pay':>14}")
    for row in cmp["rows"]:
        print(f"    {row['count']:>10,}  "
              f"{indian_format(row['meta_total']):>14}  "
              f"{indian_format(row['bsp_total']):>14}  "
              f"{indian_format(row['overpay']):>14}")
    if cmp["fee_per_msg"] <= 0:
        print("    Your BSP price is at/below Meta's rate — no markup "
              "on this category (check other categories and plan fees).")
    else:
        print("    Totals include 18% GST. BSP markup is not wrong by "
              "itself — platforms, support and tooling cost money — "
              "but you should know the number before you scale.")
    print(f"    {rate_freshness_line()}")
    return cmp


def print_report(result, count, bsp_fee=Decimal("0"), show_cost=True):
    icon = {"OK": "✅", "CHECK": "⚠️", "HIGH RISK": "🚨"}[result["verdict"]]
    print(f"\n{icon} {result['name']}  [{result['category']}]  "
          f"verdict: {result['verdict']}  "
          f"reclassification risk: {result['risk']}/100")
    for f in result["findings"]:
        mark = {"high": "  ✖", "medium": "  ⚠", "low": "  ·",
                "info": "  ✓"}[f["severity"]]
        print(f"{mark} {f['message']}")
        if f.get("fix"):
            print(f"    Fix: {f['fix']}")
    if result.get("suggested_body"):
        print(f"\n  Suggested clean body (promo lines removed — review "
              f"before use):\n    {result['suggested_body']}")
    for note in result["notes"]:
        print(f"  ℹ {note}")
    if show_cost:
        print_cost_table(count, result["category"], bsp_fee)


def _load_template(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def cmd_check(args) -> int:
    templates = []
    if args.text:
        templates.append({"name": args.name, "category": args.category,
                          "body": args.text})
    elif args.path and os.path.isdir(args.path):
        files = sorted(glob.glob(os.path.join(args.path, "*.json")))
        if not files:
            print(f"No .json templates in {args.path}", file=sys.stderr)
            return 2
        for path in files:
            try:
                templates.append(_load_template(path))
            except (OSError, json.JSONDecodeError) as exc:
                print(f"✘ {path}: {exc}", file=sys.stderr)
                return 2
    elif args.path:
        try:
            templates.append(_load_template(args.path))
        except (OSError, json.JSONDecodeError) as exc:
            print(f"✘ {args.path}: {exc}", file=sys.stderr)
            return 2
    else:
        print("give a template JSON file, a folder, or --text",
              file=sys.stderr)
        return 2

    if args.bsp_price is not None and args.bsp_markup is not None:
        print("give only one of --bsp-price / --bsp-markup",
              file=sys.stderr)
        return 2
    results = [check_template(t) for t in templates]
    if args.json:
        print(json.dumps(results, ensure_ascii=False, indent=2))
    elif len(results) == 1:
        print_report(results[0], args.count, args.bsp_fee)
    else:
        print(f"\n{'template':<36} {'category':<15} {'verdict':<10} risk")
        print("-" * 72)
        for r in results:
            icon = {"OK": "✅", "CHECK": "⚠️",
                    "HIGH RISK": "🚨"}[r["verdict"]]
            print(f"{icon} {r['name']:<34} {r['category']:<15} "
                  f"{r['verdict']:<10} {r['risk']}")
        bad = [r for r in results if r["verdict"] == "HIGH RISK"]
        print(f"\n{len(results)} templates: "
              f"{sum(r['verdict'] == 'OK' for r in results)} OK, "
              f"{sum(r['verdict'] == 'CHECK' for r in results)} CHECK, "
              f"{len(bad)} HIGH RISK")
        for r in bad:
            print_report(r, args.count, args.bsp_fee, show_cost=False)
    if (args.bsp_price is not None or args.bsp_markup is not None) \
            and not args.json and len(results) == 1 \
            and results[0]["category"] in ("utility", "marketing",
                                           "authentication"):
        print_bsp_comparison(results[0]["category"],
                             bsp_price=args.bsp_price,
                             markup_pct=args.bsp_markup)
    return 1 if any(r["verdict"] == "HIGH RISK" for r in results) else 0


def cmd_cost(args) -> int:
    if args.bsp_price is not None and args.bsp_markup is not None:
        print("give only one of --bsp-price / --bsp-markup",
              file=sys.stderr)
        return 2
    if args.bsp_price is not None or args.bsp_markup is not None:
        print_bsp_comparison(args.category, bsp_price=args.bsp_price,
                             markup_pct=args.bsp_markup)
        return 0
    if args.budget is not None:
        for cat in ("utility", "marketing", "authentication", "service"):
            n = messages_for_budget(args.budget, cat, args.bsp_fee)
            print(f"  Budget {indian_format(args.budget)} (incl. GST) buys "
                  f"~{n:,} {cat} messages to India")
        return 0
    if args.mix:
        total = Decimal("0")
        for part in args.mix.split(","):
            cat, _, num = part.partition("=")
            cat, num = cat.strip().lower(), int(num)
            c = cost(num, cat, args.bsp_fee)
            total += c["total"]
            print(f"  {num:>9,} {cat:<15} {indian_format(c['base'])} + GST "
                  f"{indian_format(c['gst'])} = {indian_format(c['total'])}")
        print(f"  {'TOTAL':<25} {indian_format(total)}"
              + (f"  (x12 months = {indian_format(total * 12)})"
                 if args.monthly else ""))
        return 0
    c = cost(args.count, args.category, args.bsp_fee)
    free = args.count - c["charged"]
    print(f"\n{args.count:,} {args.category} messages to India"
          + (f" ({free:,} free, {c['charged']:,} charged)" if free else "")
          + f" @ ₹{c['rate']}/message")
    print(f"  Base {indian_format(c['base'])} + GST 18% "
          f"{indian_format(c['gst'])} = {indian_format(c['total'])}")
    if args.monthly:
        print(f"  Monthly scenario: {indian_format(c['total'])}/month, "
              f"{indian_format(c['total'] * 12)}/year")
    print_cost_table(args.count, args.category, args.bsp_fee)
    return 0


def cmd_window(args) -> int:
    w = simulate_window(args.hours, opted_in=not args.no_opt_in,
                        category=args.category)
    print(f"\n24h window: {'OPEN' if w['window_open'] else 'CLOSED'} · "
          f"template: {'yes' if w['can_send_template'] else 'NO'} · "
          f"free-form: {'yes' if w['can_send_freeform'] else 'no'}")
    print(f"  {w['guidance']}")
    return 0 if w["can_send_template"] else 1


def cmd_plan(args) -> int:
    plan = send_plan(args.count, args.category,
                     opted_in=not args.no_opt_in,
                     hours_since_user_message=args.hours,
                     bsp_fee=args.bsp_fee)
    print(f"\nDry-run send plan — {args.count:,} {args.category} messages "
          f"to India (nothing will be sent)")
    print(f"  Window: {plan['window']['guidance']}")
    c, alt = plan["cost"], plan["alternative_cost"]
    print(f"  Cost as {args.category}: {indian_format(c['total'])} "
          f"incl. GST")
    print(f"  If it lands in the other category: "
          f"{indian_format(alt['total'])} incl. GST")
    print("  Before sending, confirm:")
    for item in plan["checklist"]:
        print(f"    ☐ {item}")
    return 0 if plan["window"]["can_send_template"] else 1


def _add_bsp_args(parser):
    parser.add_argument("--bsp-price", type=_decimal, default=None,
                        help="per-message price YOUR BSP charges for this "
                             "category (INR, before GST) — shows Meta base "
                             "vs BSP overpay at 10k/50k/100k messages")
    parser.add_argument("--bsp-markup", type=_decimal, default=None,
                        help="your BSP's markup over Meta's rate, in "
                             "percent (alternative to --bsp-price)")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="wa-template-guard",
        description="Check your WhatsApp template before Meta rejects it — "
                    "or reclassifies it as marketing and charges 7.5x. "
                    "Hindi/Hinglish-aware, India cost estimator, "
                    "dry-run safe.")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("check", help="check a template file, folder, or text")
    p.add_argument("path", nargs="?", help="template JSON file or folder")
    p.add_argument("--text", help="template body text (instead of a file)")
    p.add_argument("--category", default="utility",
                   choices=["utility", "marketing", "authentication"])
    p.add_argument("--name", default="my_template")
    p.add_argument("--count", type=int, default=10000,
                   help="messages for the cost estimate (default 10000)")
    p.add_argument("--bsp-fee", type=_decimal, default=Decimal("0"),
                   help="your BSP's per-message fee in INR, if any")
    p.add_argument("--json", action="store_true", help="machine-readable output")
    _add_bsp_args(p)
    p.set_defaults(func=cmd_check)

    p = sub.add_parser("cost", help="India cost estimate (INR + GST)")
    p.add_argument("--count", type=int, default=10000)
    p.add_argument("--category", default="utility",
                   choices=["utility", "marketing", "authentication",
                            "service"])
    p.add_argument("--bsp-fee", type=_decimal, default=Decimal("0"))
    p.add_argument("--monthly", action="store_true",
                   help="show monthly/yearly scenario")
    p.add_argument("--mix", help="e.g. utility=20000,marketing=5000")
    p.add_argument("--budget", type=_decimal,
                   help="GST-inclusive INR budget → messages it buys")
    _add_bsp_args(p)
    p.set_defaults(func=cmd_cost)

    p = sub.add_parser("window", help="24h window + opt-in simulator")
    p.add_argument("--hours", type=float, default=None,
                   help="hours since the customer last messaged you")
    p.add_argument("--category", default="utility",
                   choices=["utility", "marketing", "authentication"])
    p.add_argument("--no-opt-in", action="store_true")
    p.set_defaults(func=cmd_window)

    p = sub.add_parser("plan", help="dry-run send plan (never sends)")
    p.add_argument("--count", type=int, default=10000)
    p.add_argument("--category", default="utility",
                   choices=["utility", "marketing", "authentication"])
    p.add_argument("--hours", type=float, default=None)
    p.add_argument("--no-opt-in", action="store_true")
    p.add_argument("--bsp-fee", type=_decimal, default=Decimal("0"))
    p.set_defaults(func=cmd_plan)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
