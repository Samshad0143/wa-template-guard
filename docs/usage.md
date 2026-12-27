# Usage

## Free web checker (no install)

Open `web/index.html` in any browser — single file, offline, nothing
uploaded. Paste a template, pick the claimed category, get the
verdict, findings with fixes, cost shock table and BSP markup
comparison. See `web/README.md` for hosting/rebuilding.


## Check a template

Simple JSON format:

```json
{"name": "order_shipped", "category": "utility",
 "header": "Order shipped",
 "body": "Hi {{1}}, your order {{2}} has been shipped.",
 "footer": "Reply STOP to opt out", "buttons": ["Track order"]}
```

Meta components format (what you POST to `/<WABA_ID>/message_templates`)
is accepted as-is, including `example` sample values and typed buttons.

```bash
python3 -m wa_template_guard check my_template.json --count 50000
python3 -m wa_template_guard check templates/          # batch a folder
python3 -m wa_template_guard check --text "Namaste {{1}}, jaldi karo sirf aaj 50% off!" --category utility
python3 -m wa_template_guard check my_template.json --json   # for CI/scripts
```

Exit codes: `0` OK/CHECK · `1` HIGH RISK found · `2` input error — so
it drops into CI as a pre-submit gate.

## Cost

```bash
python3 -m wa_template_guard cost --count 100000 --category marketing
python3 -m wa_template_guard cost --mix utility=20000,marketing=5000 --monthly
python3 -m wa_template_guard cost --budget 10000        # reverse: budget → messages
python3 -m wa_template_guard cost --count 50000 --bsp-fee 0.05
python3 -m wa_template_guard cost --category marketing --bsp-price 1.20
python3 -m wa_template_guard cost --category utility --bsp-markup 40
```

`--bsp-price` is the per-message price **your** BSP/platform charges
for that category (before GST, from your invoice/plan);
`--bsp-markup` is the same thing as a percentage over Meta's rate.
Both print Meta-direct vs via-your-BSP totals and the extra you pay
at 10k/50k/100k messages, GST included. No BSP is named and no BSP
price is assumed. `check` accepts the same flags.

Every cost output carries the rate freshness stamp (effective /
verified / next-check dates). Procedure: `docs/rate-card-updates.md`.

## 24h window + dry-run plan

```bash
python3 -m wa_template_guard window --hours 30 --category utility
python3 -m wa_template_guard plan --count 50000 --category utility --hours 30
```

`plan` never sends anything — it shows window status, cost in both
categories, and the pre-send checklist.

## As a library

```python
from wa_template_guard import check_template, cost, simulate_window
result = check_template({"name": "x", "category": "utility",
                         "body": "Hi {{1}}, your order is shipped."})
print(result["verdict"], result["risk"])
```
