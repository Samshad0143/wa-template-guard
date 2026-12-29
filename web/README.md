# WaTemplateGuard web checker

`index.html` is the free web checker: one self-contained file, no
backend; the checker makes no network calls with your template
(only the Inter font stylesheet loads externally) and it works
offline and from `file://` with a system-font fallback. Paste a
template, pick the claimed category, get the verdict, findings
with plain-language fixes, the utility-vs-marketing cost shock table, and a
BSP markup comparison. Nothing you paste leaves the browser.

## Hosting

Host that single file anywhere static — GitHub Pages, Netlify,
Cloudflare Pages, or your own site. No build step on the host, no
environment variables, no analytics by default.

## Rebuilding after rule/rate changes

`index.html` is **generated**. The checker rules and rate card are
injected from `wa_template_guard/core.py` + `rates.json` so the web
page can never drift from the CLI:

```bash
python3 scripts/build_web.py
python3 -m unittest discover -s tests   # includes Python↔web parity
```

Edit `web/template.html` for layout/copy, `core.py` for rules,
`rates.json` for rates (see `docs/rate-card-updates.md`) — then
rebuild. Never hand-edit `index.html`.
