# WaTemplateGuard

**Check your WhatsApp template before Meta rejects it — or reclassifies
it as marketing and charges you 7.5x.**

Hindi/Hinglish-aware template checker + India cost estimator for the
official WhatsApp Business Platform. **Free web checker** (one HTML
file, runs in your browser), CLI, agent skill for all coding
agents, and an MCP server. No dependencies, no API keys,
never sends a message, nothing you paste leaves your machine.
(The web page loads only the Inter font stylesheet externally;
the checker itself makes no network calls with your template.)

## The expensive mistake this catches

In India, a marketing message costs **₹0.8631** and a utility message
**₹0.115** (Meta INR rate card, eff. 1 Oct 2026, +18% GST). Write
promotional language inside a "utility" template and Meta can
reclassify it as marketing — or reject it. At 50,000 messages that one
line costs **₹44,137.90 extra**.

```bash
python3 -m wa_template_guard check samples/13_hinglish_jaldi.json --count 50000
```

```
🚨 13_hinglish_jaldi  [utility]  verdict: HIGH RISK  reclassification risk: 100/100
  ✖ Promotional language inside a UTILITY template: 'don't miss the chance'
    (Hinglish); 'only today' urgency; price-promotion language; urgency
    (Hinglish: 'jaldi'). Meta can reclassify this as MARKETING (7.5x cost
    in India) or reject it.
    Fix: Remove the promotional line, or move it to a separate MARKETING
    template. Keep utility to the customer-action update only (order,
    payment, appointment, bill).

  Suggested clean body (promo lines removed — review before use):
    Namaste {{1}}, aapke account mein naya update hai.

  Cost for 50,000 delivered messages to India (Meta INR card eff. 1 Oct 2026, +18% GST):
    utility    ₹5,750.00 + GST ₹1,035.00 = ₹6,785.00  ← you claimed this
    marketing  ₹43,155.00 + GST ₹7,767.90 = ₹50,922.90  ← if Meta reclassifies it
    Difference: ₹44,137.90 extra — marketing is 7.5x the utility price.
```

And a clean template passes clean:

```
✅ order_update_v2  [utility]  verdict: OK  reclassification risk: 0/100
  ✓ Reads as a genuine utility update tied to a customer action.
```

## What it checks

- **Reclassification risk** — promotional English, Hindi, Hinglish and
  Devanagari ("jaldi karo", "sirf aaj", "muft", "आज ही…40% छूट") inside
  utility/authentication templates, including the traps Meta counts as
  marketing without discount words: new-collection announcements,
  win-backs, abandoned-cart nudges, back-in-stock alerts. Transactional
  wording ("reschedule free of charge", delivery-partner code handover)
  is not flagged.
- **Rejection risks** — Meta format limits (header/body/footer/buttons),
  variable sequence/mixing/position, missing sample values, URL
  shorteners, authentication rules, sensitive-data asks (OTP/PIN/card).
  Every finding comes with a plain-language fix.
- **India cost, exact to the paise** — category × volume × GST, BSP
  per-message fee, monthly scenarios, category mix, and the reverse:
  budget → messages. Decimal math, Indian digit grouping.
- **BSP markup comparison** — enter the per-message price your
  BSP/platform charges you (or its markup %) and see Meta-direct vs
  via-your-BSP totals and the extra you pay at 10k/50k/100k messages.
  No BSP is named and no BSP price is assumed — your number, our
  arithmetic.
- **24h window + opt-in simulator** and a dry-run send plan with a
  pre-send checklist. It never sends anything.

Input: simple JSON or Meta's components JSON (the exact shape you POST
to `/<WABA_ID>/message_templates`), single file, raw text, or a whole
folder in batch. `--json` output and CI exit codes (`1` = HIGH RISK)
make it a pre-submit gate.

## Free web checker (no install)

Open [`web/index.html`](web/index.html) in any browser — or host that
single file anywhere (GitHub Pages, Netlify, your own site). Paste a
template, pick the category you will claim, and get the verdict,
findings with plain-language fixes, the utility-vs-marketing cost shock
table, and a BSP markup comparison. Your template is never uploaded; the checker
runs entirely in your browser (only the font stylesheet loads externally,
and the page still works offline with a system-font fallback).

## Quick start

```bash
git clone https://github.com/Samshad0143/wa-template-guard.git wa-template-guard && cd wa-template-guard
python3 -m wa_template_guard check samples            # 26 samples, batch
python3 -m wa_template_guard cost --count 100000 --category marketing
python3 -m wa_template_guard cost --budget 10000      # ₹10k buys how many?
python3 -m wa_template_guard cost --category marketing --bsp-price 1.20
python3 -m wa_template_guard cost --category utility --bsp-markup 40
python3 -m wa_template_guard window --hours 30
python3 -m wa_template_guard plan --count 50000 --hours 30
```

## Use it with your coding agent

Agent skill (Agent Skills standard — Claude Code, Codex, Cursor,
Gemini CLI, OpenCode):

```bash
python3 scripts/install.py --agent claude --target /path/to/project
```

MCP server (stdlib-only): `python3 -m wa_template_guard.mcp_server`
with `check_template`, `estimate_cost`, `simulate_window` tools.
See [docs/install.md](docs/install.md) and [docs/usage.md](docs/usage.md).

## Limitations

- **Passing ≠ Meta approval.** Meta's review also judges meaning and
  policy. This catches the common, expensive mistakes early.
- Rule/phrase-based: a cleverly-worded promotion with no known phrases
  can slip through; unusual transactional wording can be flagged.
  Found a case it gets wrong? Open an issue or send a pull request —
  real-template reports make the rules better for everyone, see
  [CONTRIBUTING.md](CONTRIBUTING.md).
- India INR rates only (Meta card eff. 1 Oct 2026, verified
  25 Dec 2026, next check 1 Apr 2027 — see
  [docs/rate-card-updates.md](docs/rate-card-updates.md)). Meta changes
  rates quarterly — every cost output carries the freshness stamp;
  verify before budgeting. Volume tiers are not included; add your
  BSP fee with `--bsp-fee` or compare it with `--bsp-price`.
- Official WhatsApp Business Platform only. No unofficial or
  personal-number automation, no sending, no API keys — by design.

## Docs

[Install](docs/install.md) · [Usage](docs/usage.md) · [FAQ](docs/faq.md) ·
[Rate-card updates](docs/rate-card-updates.md) ·
[Changelog](CHANGELOG.md) · [Contributing](CONTRIBUTING.md)

## License

MIT © 2026 Sam. Not affiliated with Meta or WhatsApp.
