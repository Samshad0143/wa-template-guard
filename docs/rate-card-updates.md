# Rate-card freshness — how rates stay correct

A cost guard with stale rates is worse than no guard: one wrong quarter
and every ₹ figure is a lie. So rates live in exactly one place, carry
their dates everywhere they are shown, and get re-verified on a fixed
quarterly procedure.

## Single source of truth

[`wa_template_guard/rates.json`](../wa_template_guard/rates.json) holds
the rates, GST, free-service allowance, effective date, verification
date, next-check date and source. Everything reads from it:

- CLI / MCP / Python API (`wa_template_guard/core.py` loads it)
- the web checker (`scripts/build_web.py` injects it into
  `web/index.html` at build time)

Docs and skill references quote the same numbers in prose; the
quarterly procedure below updates them in the same commit.

## What users see

Every cost output — CLI table, web checker, BSP comparison — ends with:

> Rates: Meta INR card eff. 1 Oct 2026, verified 25 Dec 2026, next
> check 1 Apr 2027. Verify on Meta's pricing page before budgeting.

## Quarterly update procedure (Jan / Apr / Jul / Oct)

Meta publishes rate cards quarterly. On the 1st of each quarter month:

1. Open Meta's WhatsApp Business Platform pricing page
   (developers.facebook.com/docs/whatsapp/pricing) and read the India
   (INR) per-delivered-message rates for marketing, utility,
   authentication and service.
2. Cross-check against at least one independent publication of the
   same card. If sources disagree, trust Meta's page and note the
   disagreement in the changelog.
3. If rates changed: update `rates.json` (`rates`, `effective_date`,
   `effective_label`), and every prose quote (README, `docs/faq.md`,
   `skill/whatsapp-template-guard/references/india-pricing.md`,
   `SKILL.md`). Update hand-computed test expectations in
   `tests/test_guard.py`.
4. Whether or not rates changed: set `verified_on` /
   `verified_label` to today and `next_check_date` /
   `next_check_label` to the next quarter's 1st.
5. Rebuild the web checker: `python3 scripts/build_web.py`
6. Run the full suite: `python3 -m unittest discover -s tests`
   (includes the Python↔web parity test).
7. Add a CHANGELOG entry — even if the entry is "rates verified
   unchanged" — so the freshness trail is public and auditable.

## Current card

- Marketing ₹0.8631 · Utility ₹0.115 · Authentication ₹0.115 ·
  Service ₹0.115 per delivered message to India, before tax
- GST 18% on top for Indian billing
- First 1,000 service messages/month per number free
- Effective 1 Oct 2026; India rates unchanged on the 1 Jan 2027 card
- Verified 25 Dec 2026 · Next check 1 Apr 2027

BSP/platform fees are never baked in — they vary by provider and plan.
Enter your own with `--bsp-price` / `--bsp-markup` (CLI) or the BSP
fields in the web checker.
