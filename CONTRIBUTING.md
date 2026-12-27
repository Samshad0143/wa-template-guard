# Contributing

The most valuable contribution is a **real template** the checker got
wrong — a false positive Meta approved as utility, or a violation it
missed. Redact names, numbers and order details, then open an issue
with the template JSON, the category Meta actually gave it, and the
checker output.

## Development

Python 3.9+ standard library only — no dependencies, ever. That is a
feature: anyone can run this anywhere, offline.

```bash
python3 -m unittest discover -s tests -v
python3 -m wa_template_guard check samples
```

Rules for changes:
- New promotional phrases need a sample template proving the catch, and
  must not break the clean samples (0 false positives is the bar).
- Rate changes need a source and date; update `core.py`, the pricing
  reference, and the hand-computed cost tests together.
- Official WhatsApp Business Platform only. No unofficial/personal-
  number automation, no sending, no API-key handling.
