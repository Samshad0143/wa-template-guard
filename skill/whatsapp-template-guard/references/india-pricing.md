# India pricing — INR + GST

Meta INR rate card, effective **1 Oct 2026** (India rates unchanged on
the 1 Jan 2027 card), per **delivered** message to an Indian (+91)
number, before tax:

| Category | Rate / message |
|---|---|
| Marketing | ₹0.8631 |
| Utility | ₹0.115 |
| Authentication | ₹0.115 |
| Service (24h window replies) | ₹0.115, first 1,000/month per number free |

GST 18% applies on top for Indian billing. Your BSP/platform may add a
per-message fee — add it with `--bsp-fee`.

Worked examples (GST included):
- 50,000 utility = ₹6,785.00 · same send as marketing = ₹50,922.90
  (difference ₹44,137.90 — the reclassification shock)
- 1,00,000 marketing = ₹1,01,845.80 · 1,00,000 utility = ₹13,570.00

Meta can change rates quarterly. Verify on Meta's WhatsApp Business
Platform pricing page before budgeting. Volume tiers and BSP markups
are not in the base rate.
