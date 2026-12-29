#!/usr/bin/env python3
"""Build web/index.html from web/template.html.

Injects the checker rules + rate card straight from
wa_template_guard/core.py and rates.json, so the web checker can never
silently drift from the CLI. Run after any rule/rate change:

    python3 scripts/build_web.py

Then run the parity test (tests/test_parity.py) — it executes the built
page's JS core in Node against every sample and compares with Python.
"""

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from wa_template_guard import core  # noqa: E402


def guard_data() -> dict:
    return {
        "promo_rules": [[p, w, r] for p, w, r in core.PROMO_RULES],
        "free_exclusions": core.FREE_EXCLUSIONS,
        "transactional": core.TRANSACTIONAL,
        "sensitive_ask": [[p, r] for p, r in core.SENSITIVE_ASK],
        "shorteners": core.SHORTENERS,
        "rates": {k: float(v) for k, v in core.RATES.items()},
        "gst_rate": float(core.GST_RATE),
        "free_service_per_month": core.FREE_SERVICE_PER_MONTH,
        "rate_card": core.RATE_CARD,
    }


def main() -> int:
    template_path = os.path.join(ROOT, "web", "template.html")
    out_path = os.path.join(ROOT, "web", "index.html")
    with open(template_path, encoding="utf-8") as fh:
        html = fh.read()
    marker = "__GUARD_DATA_JSON__"
    if marker not in html:
        print(f"marker {marker} not found in template", file=sys.stderr)
        return 1
    data = json.dumps(guard_data(), ensure_ascii=False)
    html = html.replace(marker, data)
    # Privacy guarantee: no external scripts/images and no network calls
    # with template data. Only the Inter font stylesheet (with system-font
    # fallback, so the page still works from file://) and plain links to
    # the GitHub repo may point outside.
    allowed = (
        "https://fonts.googleapis.com",
        "https://fonts.gstatic.com",
        "https://github.com/Samshad0143/wa-template-guard",
    )
    scrubbed = html
    for url in allowed:
        scrubbed = scrubbed.replace(url, "")
    if 'src="http' in scrubbed or "src='http" in scrubbed \
            or 'href="http' in scrubbed or "href='http" in scrubbed:
        print("unexpected external resource found — checker must stay "
              "local-only", file=sys.stderr)
        return 1
    with open(out_path, "w", encoding="utf-8") as fh:
        fh.write(html)
    print(f"built {out_path} ({len(html):,} bytes, "
          f"{len(core.PROMO_RULES)} promo rules, rates eff. "
          f"{core.RATE_CARD_DATE})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
