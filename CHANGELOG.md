# Changelog

## [Unreleased]

- English-primary copy everywhere: web checker UI, FAQ, finding fixes
  (CLI, web, MCP) and docs are now in English. Hindi/Hinglish/Devanagari
  detection is unchanged — it stays a first-class capability, shown in
  the examples.

## [0.1.0] - 2026-12-27

First release.

- Free web checker (`web/index.html`): single self-contained HTML file,
  no backend, no network, works offline/`file://` — paste a template,
  pick the claimed category, instant verdict + findings with fixes +
  cost shock table + BSP markup comparison. Rules and rates are
  generated from the Python core (`scripts/build_web.py`) and a
  Python↔web parity test runs the shipped JS against every sample.
- BSP markup comparison in CLI and web checker: `--bsp-price` /
  `--bsp-markup` shows Meta-direct vs via-your-BSP totals and the
  GST-inclusive extra at 10k/50k/100k messages. No BSP named, no BSP
  price assumed — you enter your own number.
- Rate-card freshness system: rates moved to a single
  `wa_template_guard/rates.json` (effective/verified/next-check dates
  + source); every cost output carries the freshness stamp; quarterly
  update procedure documented in `docs/rate-card-updates.md`.
  Rates verified 25 Dec 2026 (Meta INR card eff. 1 Oct 2026, India
  unchanged on the 1 Jan 2027 card); next check 1 Apr 2027.

- Template checker: reclassification risk (promotional English /
  Hindi / Hinglish / Devanagari inside utility or authentication
  templates), Meta format limits, variable rules, sample-value checks,
  URL-shortener and sensitive-data-ask detection — every finding with a
  plain-language fix and a suggested clean body.
- Simple JSON and Meta components JSON input; single file, raw text, or
  batch folder; `--json` output and CI-friendly exit codes.
- India cost estimator: INR + 18% GST by category, BSP fee, monthly
  scenarios, category mix, budget → messages reverse calculation.
  Meta INR rate card effective 1 Oct 2026.
- 24h-window + opt-in simulator and dry-run send plan (never sends).
- Agent skill for all coding agents (Agent Skills standard) with
  category, format, pricing and window references.
- Stdlib-only MCP server: `check_template`, `estimate_cost`,
  `simulate_window`.
- 26 sample templates with expected verdicts; full test suite.
