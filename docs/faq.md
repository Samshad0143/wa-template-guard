# FAQ

**Does passing guarantee Meta approval?**
No. This catches the common, expensive mistakes — promotional language
in utility templates, format violations, missing samples, shortener
links, sensitive-data asks. Meta's review also judges meaning and
policy. Anyone promising guaranteed approval is selling something.

**Why does category matter so much in India?**
Marketing costs ₹0.8631/message, utility ₹0.115 — 7.5x. One
reclassified template at 50,000 messages is ₹44,137.90 extra (GST
included). See `skill/.../references/india-pricing.md`.

**Does it send messages or need my API key?**
Never. Analysis only, fully offline, no keys, no account. It works
before you have a WhatsApp Business account at all.

**Is this for the official API or personal-number automation?**
Official WhatsApp Business Platform only. Unofficial/personal-number
automation violates WhatsApp's terms and gets numbers banned — this
tool will not help with that.

**My BSP charges extra per message. Included?**
Add it: `--bsp-fee 0.05`. Or compare the markup directly:
`cost --category marketing --bsp-price 1.20` (your BSP's per-message
price) or `--bsp-markup 40` shows Meta-direct vs via-your-BSP totals
and the extra at 10k/50k/100k messages. No BSP is named and no BSP
price is assumed — you enter your own number.

**How fresh are the rates?**
Meta INR card eff. 1 Oct 2026 (India unchanged on the 1 Jan 2027
card), verified 25 Dec 2026, next check 1 Apr 2027. Rates live in one
file (`wa_template_guard/rates.json`), every cost output shows the
freshness stamp, and the quarterly re-verification procedure is in
`docs/rate-card-updates.md`. Still verify on Meta's pricing page
before budgeting — Meta changes rates quarterly.

**Is there a web version?**
Yes — `web/index.html`, one self-contained file. Open it in a browser
or host it anywhere static; it runs fully offline and your template
never leaves your machine.

**Hindi/Hinglish templates?**
First-class: Roman Hinglish and Devanagari promotional phrases are
detected alongside English. Transactional wording like "reschedule
free of charge" is not flagged.

**What if it flags something Meta would approve (or misses something)?**
It is phrase/rule-based, not Meta's reviewer. Treat HIGH RISK as "fix
or relabel before submitting", CHECK as "a reviewer may read this as
marketing". Real-template false positives/negatives are the most
valuable issue you can file — see CONTRIBUTING.
