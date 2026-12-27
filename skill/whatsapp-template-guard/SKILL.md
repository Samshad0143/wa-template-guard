---
name: whatsapp-template-guard
description: Check WhatsApp Business message templates before submitting them to Meta — catch promotional Hindi/Hinglish/English language hiding inside utility templates (reclassified as marketing, 7.5x cost in India), Meta format rejection risks, and estimate India INR + GST cost. Use whenever writing, reviewing, or pricing a WhatsApp template, utility vs marketing category, 24h window, or opt-in question.
---

# WhatsApp Template Guard

Check the template **before** Meta does. A utility template with
promotional language gets reclassified as marketing — in India that is
₹0.8631 vs ₹0.115 per delivered message, **7.5x the cost** — or rejected
outright. This skill catches that early, in English, Hindi, Hinglish and
Devanagari, and prices the send in INR + GST.

Analysis only. Never send a message, never ask for API keys or tokens,
never use unofficial/personal-number tooling. Official WhatsApp Business
Platform rules only.

## The workflow (always in this order)

1. **Get the template** — name, category (utility / marketing /
   authentication), header, body, footer, buttons, sample values. Accept
   the simple JSON shape or Meta's components JSON; both work.
2. **Run the checker** if the repo is available:
   `python3 -m wa_template_guard check <file.json> --count <volume>`
   (batch: pass a folder; raw text: `--text "..." --category utility`).
   If you cannot run it, apply the rules in `references/` manually and
   say so.
3. **Report verdict first**: OK / CHECK / HIGH RISK + reclassification
   risk score, then each finding with its plain-language fix, then the
   cost table (claimed category vs reclassified, GST included).
4. **Offer the clean rewrite** when promotional lines sit inside a
   utility template: utility keeps only the customer-action update
   (order, payment, appointment, bill); the promotion moves to its own
   marketing template with opt-in.
5. **State the limit**: passing this check does not guarantee Meta
   approval. Meta's review also judges meaning and policy.

## Hard rules

1. **Utility = customer-action update only.** Order shipped, payment
   receipt, appointment reminder, bill due. Anything selling — discount,
   offer, sale, urgency ("jaldi karo", "sirf aaj"), freebie, new
   collection, win-back, abandoned-cart nudge, back-in-stock — is
   marketing by Meta's definition, even without discount words.
2. **Authentication = code only.** No links, no promotion, `{{1}}` for
   the code, basic security text.
3. **Marketing needs explicit opt-in.** No opt-in, no send. Keep proof.
4. **24h window:** free-form replies only within 24h of the customer's
   last message (service category, first 1,000/month free). Outside it,
   approved templates only.
5. **Format limits:** name `lowercase_underscores` ≤512 · header text
   ≤60 chars, ≤1 variable, no formatting · body ≤1024, must not start or
   end with a variable, no adjacent variables · footer ≤60, no variables
   · button label ≤25, ≤10 buttons, ≤2 URL, ≤1 phone, ≤1 copy-code ·
   variables sequential `{{1}} {{2}}` or consistently named, never
   mixed, no spaces/#/$/% inside braces · sample values required ·
   no URL shorteners.
6. **Never ask for sensitive data** in a template (OTP, PIN, card
   number, password, Aadhaar). Delivery-partner code handover is the
   one legitimate exception.
7. **Price honestly:** India rates (Meta INR card eff. 1 Oct 2026):
   marketing ₹0.8631, utility/authentication/service ₹0.115 per
   delivered message + 18% GST; service first 1,000/month free. Add the
   BSP's per-message fee if the user has one. Rates can change
   quarterly — tell the user to verify before budgeting.
8. **Hindi/Hinglish is first-class.** "Jaldi karo", "sirf aaj", "muft",
   "chhoot", "आज ही", "छूट" are promotional signals exactly like
   "hurry" and "discount". Transactional "free" ("reschedule free of
   charge") is not.

## References

- `references/category-rules.md` — utility vs marketing vs
  authentication, with Hindi/Hinglish examples of each trap.
- `references/format-limits.md` — every Meta limit and rejection reason
  the checker enforces.
- `references/india-pricing.md` — rates, GST, BSP fees, worked examples.
- `references/window-and-optin.md` — 24h window, opt-in, quality rating.

## MCP server

The repo ships a stdlib-only MCP server (`check_template`,
`estimate_cost`, `simulate_window`):
`python3 -m wa_template_guard.mcp_server` — see docs/install.md for
client configuration.
