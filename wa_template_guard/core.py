"""WaTemplateGuard core — check a WhatsApp template before Meta does.

Analysis only. No network, no API keys, never sends a message.
Official WhatsApp Business Platform rules only.

Rates: Meta INR rate card effective 1 Oct 2026 (unchanged for India on the
1 Jan 2027 card), per delivered message to an Indian (+91) number, before
tax: marketing ₹0.8631 · utility ₹0.115 · authentication ₹0.115 ·
service ₹0.115 (first 1,000 service messages/month per number free).
GST 18% on top for Indian billing. Meta can change rates quarterly —
verify on Meta's WhatsApp Business Platform pricing page before budgeting.

Passing this check does NOT guarantee Meta approval. It catches the
common, expensive mistakes early: promotional language hiding inside a
utility template (reclassified as marketing = 7.5x cost in India), format
problems Meta rejects for, and what a send will actually cost.
"""

from __future__ import annotations

import json
import os
import re
from decimal import Decimal, ROUND_HALF_UP

__version__ = "0.1.0"


def _load_rate_card() -> dict:
    """Single source of truth for rates: rates.json next to this file.

    The web checker is generated from the same file (scripts/build_web.py),
    so CLI, MCP, skill docs and web page can never silently disagree.
    Update procedure: docs/rate-card-updates.md.
    """
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        "rates.json")
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


RATE_CARD = _load_rate_card()
RATES = {k: Decimal(v) for k, v in RATE_CARD["rates"].items()}
GST_RATE = Decimal(RATE_CARD["gst_rate"])
FREE_SERVICE_PER_MONTH = int(RATE_CARD["free_service_per_month"])
RATE_CARD_DATE = RATE_CARD["effective_label"]
RATES_VERIFIED_LABEL = RATE_CARD["verified_label"]
RATES_NEXT_CHECK_LABEL = RATE_CARD["next_check_label"]


def rate_freshness_line() -> str:
    """One-line freshness stamp shown wherever money is quoted."""
    return (f"Rates: Meta INR card eff. {RATE_CARD_DATE}, verified "
            f"{RATES_VERIFIED_LABEL}, next check {RATES_NEXT_CHECK_LABEL}. "
            "Verify on Meta's pricing page before budgeting.")

# (pattern, weight, plain-language reason). English + Hindi/Hinglish +
# Devanagari, because that is how Indian businesses actually write templates.
PROMO_RULES = [
    (r"\b\d{1,3}\s?%\s*(off|discount|chhoot|chhut)\b", 40, "percentage discount"),
    (r"\b(discount|chhoot|chhut)\b", 35, "discount language"),
    ("छूट", 35, "discount language (Devanagari)"),
    (r"\b(offer|offers)\b", 30, "'offer' language"),
    ("ऑफर", 30, "'offer' language (Devanagari)"),
    (r"\b(sale|dhamaka|loot|biggest sale|mega sale)\b", 35, "sale language"),
    ("सेल", 30, "sale language (Devanagari)"),
    (r"\b(coupon|promo ?code|voucher)\b", 35, "coupon / promo code"),
    (r"\b(cashback|win|winner|prize|lucky draw|inaam)\b", 35, "win / cashback language"),
    ("इनाम", 35, "prize language (Devanagari)"),
    (r"\b(shop now|buy now|order now|book now|kharid\w*|abhi kharid\w*)\b", 30, "buy-now call to action"),
    ("खरीदें", 30, "buy call to action (Devanagari)"),
    (r"\b(limited (time|period|offer)|hurry|act fast|don'?t miss|last chance)\b", 30, "urgency / scarcity"),
    (r"\b(jaldi karo|jaldi karein|jaldi|turant order)\b", 25, "urgency (Hinglish: 'jaldi')"),
    ("जल्दी", 25, "urgency (Devanagari)"),
    (r"\b(sirf aaj|aaj hi|today only|only today|aaj ke liye)\b", 30, "'only today' urgency"),
    ("आज ही", 30, "'today itself' urgency (Devanagari)"),
    ("सिर्फ आज", 30, "'only today' urgency (Devanagari)"),
    (r"\bfree (gift|delivery|consultation|trial|sample|shipping)\b", 30, "freebie offer"),
    (r"\bmuft\b", 30, "freebie language (Hinglish: 'muft')"),
    ("मुफ़्त", 30, "freebie language (Devanagari)"),
    ("मुफ्त", 30, "freebie language (Devanagari)"),
    (r"\b(special price|special offer|best price|lowest price|sasta|sasti|kam daam)\b", 25, "price-promotion language"),
    # Meta counts product announcements, win-backs and cart nudges as
    # marketing even without discount words — strong signals.
    (r"\b(new collection|new launch|just launched|naya collection|nayi range|new arrivals?|latest (styles?|collection|range))\b", 35, "new-product announcement (marketing by Meta's definition)"),
    (r"\b(we miss you|miss kar rahe|come back|wapas aaiye|wapas aao)\b", 35, "win-back language (marketing by Meta's definition)"),
    (r"\b(cart|basket)\b.{0,40}\b(waiting|left|pending|complete|finish)\b", 35, "abandoned-cart nudge (marketing by Meta's definition)"),
    (r"\b(back in stock|price drop|price dropped|daam kam ho gaya)\b", 35, "back-in-stock / price-drop alert (marketing)"),
    (r"\b(exclusive|members only|vip offer)\b", 20, "exclusivity language"),
    (r"\b(mauka|mauqa|avsar)\b.{0,20}\b(haath|miss|gawao|mat)\b", 25, "'don't miss the chance' (Hinglish)"),
    ("मौका", 20, "'chance/opportunity' language (Devanagari)"),
    (r"\b(festival|diwali|eid|holi|christmas|new year)\b.{0,30}\b(offer|sale|discount|dhamaka|gift)\b", 35, "festival promotion"),
    (r"₹\s?\d[\d,]*\s*(off|ki chhoot|ka discount)", 40, "rupee-amount discount"),
    (r"\buse code\b", 35, "'use code' promotion"),
    (r"\bfree\b", 12, "'free' — check it is not a freebie offer"),
]

FREE_EXCLUSIONS = ["free of charge", "free reschedule", "reschedule free",
                   "cancel free", "free cancellation", "toll free", "toll-free"]

SHORTENERS = ["bit.ly", "tinyurl.com", "t.co/", "goo.gl", "cutt.ly", "rb.gy",
              "shorturl.at", "is.gd", "ow.ly"]

# A real utility template is tied to something the customer did or asked for.
TRANSACTIONAL = [
    r"\border\b", r"\bshipped\b", r"\bdeliver(y|ed|ing)?\b", r"\bpayment\b",
    r"\bbill\b", r"\binvoice\b", r"\bappointment\b", r"\bbooking\b",
    r"\bticket\b", r"\brefund\b", r"\baccount\b", r"\bdue\b", r"\breminder\b",
    r"\botp\b", r"\bcode is\b", r"\bconfirmed\b", r"\bscheduled\b",
    r"\bvisit\b", r"\bstatement\b", r"\breceipt\b", r"\btracking\b",
    "ऑर्डर", "भुगतान", "बिल", "अपॉइंटमेंट", "डिलीवरी",
]

# Asking for sensitive data in a template = rejection / policy risk.
SENSITIVE_ASK = [
    (r"\b(card number|cvv|pin number|password|net ?banking password)\b",
     "asks for card/PIN/password details"),
    # Delivery-partner code handover ("share code {{3}} with the delivery
    # partner") is legitimate; asking for an OTP/PIN is not.
    (r"\b(share|send|batao|bhejo)\b.{0,25}\b(otp|pin)\b",
     "asks the customer to share an OTP/PIN"),
    (r"\b(share|send)\b.{0,25}\bcode\b.{0,25}\b(agent|executive|our team|us)\b",
     "asks the customer to share a code with an agent"),
    (r"\b(aadhaar|aadhar)\b.{0,20}\b(number|no\.?|bhejo|share)\b",
     "asks for an Aadhaar number"),
]


def indian_format(amount: Decimal) -> str:
    """Format a Decimal with Indian digit grouping: ₹1,23,456.78"""
    q = amount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    sign = "-" if q < 0 else ""
    whole, _, frac = f"{abs(q):.2f}".partition(".")
    if len(whole) > 3:
        head, tail = whole[:-3], whole[-3:]
        parts = []
        while len(head) > 2:
            parts.insert(0, head[-2:])
            head = head[:-2]
        if head:
            parts.insert(0, head)
        whole = ",".join(parts + [tail])
    return f"{sign}₹{whole}.{frac}"


def cost(count: int, category: str, bsp_fee: Decimal = Decimal("0")) -> dict:
    """Exact cost for `count` delivered messages. Decimal math, no float drift.

    bsp_fee: optional per-message fee your BSP/platform charges on top of
    Meta's rate (before GST). Default 0 = Meta rate only.
    """
    if category not in RATES:
        raise ValueError(f"unknown category {category!r}")
    if count < 0:
        raise ValueError("count cannot be negative")
    rate = RATES[category] + bsp_fee
    charged = count
    if category == "service":
        charged = max(0, count - FREE_SERVICE_PER_MONTH)
    base = (rate * charged).quantize(Decimal("0.0001"))
    gst = (base * GST_RATE).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    total = (base + gst).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return {"count": count, "charged": charged, "rate": rate,
            "meta_rate": RATES[category], "bsp_fee": bsp_fee,
            "base": base, "gst": gst, "total": total, "category": category}


def messages_for_budget(budget_inr, category: str,
                        bsp_fee: Decimal = Decimal("0")) -> int:
    """How many delivered messages fit in a GST-inclusive budget (INR)."""
    budget = Decimal(str(budget_inr))
    per_msg_total = (RATES[category] + bsp_fee) * (1 + GST_RATE)
    if per_msg_total <= 0:
        return 0
    n = int(budget / per_msg_total)
    if category == "service":
        n += FREE_SERVICE_PER_MONTH
    # Verify against exact rounding; step down if we overshot by a paise.
    while n > 0 and cost(n, category, bsp_fee)["total"] > budget:
        n -= 1
    return n


def bsp_comparison(category: str, bsp_price=None, markup_pct=None,
                   counts=(10000, 50000, 100000)) -> dict:
    """Meta base price vs what your BSP/platform actually charges you.

    Give ONE of:
      bsp_price  — per-message price your BSP charges for this category
                   (INR, before GST), e.g. Decimal("1.20")
      markup_pct — BSP markup over Meta's rate in percent, e.g. 40

    No BSP is named and no BSP's price is assumed: you enter your own
    number from your invoice/plan, the tool only does the arithmetic.
    GST 18% is applied to both sides, so the overpay is the real
    GST-inclusive difference. A BSP price at/below Meta's rate is
    reported as-is (some plans bundle it) — never massaged.
    """
    if category not in RATES:
        raise ValueError(f"unknown category {category!r}")
    if (bsp_price is None) == (markup_pct is None):
        raise ValueError("give exactly one of bsp_price / markup_pct")
    meta_rate = RATES[category]
    if bsp_price is not None:
        bsp_rate = Decimal(str(bsp_price))
    else:
        bsp_rate = (meta_rate * (1 + Decimal(str(markup_pct)) / 100)
                    ).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
    if bsp_rate < 0:
        raise ValueError("BSP price cannot be negative")
    fee = bsp_rate - meta_rate  # may be <= 0; cost() handles it honestly
    rows = []
    for n in counts:
        meta_total = cost(n, category)["total"]
        bsp_total = cost(n, category, fee)["total"]
        rows.append({"count": n, "meta_total": meta_total,
                     "bsp_total": bsp_total,
                     "overpay": bsp_total - meta_total})
    markup = ((fee / meta_rate * 100).quantize(Decimal("0.1"))
              if meta_rate else Decimal("0"))
    return {"category": category, "meta_rate": meta_rate,
            "bsp_rate": bsp_rate, "fee_per_msg": fee,
            "markup_pct": markup, "rows": rows}


def normalize_template(tpl: dict) -> dict:
    """Accept both the simple format and Meta's components JSON format.

    Simple:  {name, category, language?, header, body, footer, buttons:[str]}
    Meta:    {name, category, language, components:[{type:HEADER|BODY|
             FOOTER|BUTTONS, format?, text?, buttons:[{type,text,url,
             phone_number}], example:{...}}]}
    Returns the simple shape plus button detail and sample values.
    """
    if not isinstance(tpl, dict):
        raise ValueError("template must be a JSON object")
    out = {
        "name": tpl.get("name", "(unnamed)"),
        "category": (tpl.get("category") or "").strip().lower(),
        "language": tpl.get("language") or "",
        "header": tpl.get("header") or "",
        "header_format": "TEXT",
        "body": tpl.get("body") or "",
        "footer": tpl.get("footer") or "",
        "buttons": [],
        "button_detail": [],
        "samples": {},
        "source_format": "simple",
    }
    for b in tpl.get("buttons") or []:
        if isinstance(b, dict):
            out["button_detail"].append(b)
            out["buttons"].append(b.get("text", ""))
        else:
            out["buttons"].append(str(b))
            out["button_detail"].append({"type": "QUICK_REPLY", "text": str(b)})

    components = tpl.get("components")
    if isinstance(components, list) and components:
        out["source_format"] = "meta-components"
        for comp in components:
            if not isinstance(comp, dict):
                continue
            ctype = (comp.get("type") or "").upper()
            if ctype == "HEADER":
                out["header_format"] = (comp.get("format") or "TEXT").upper()
                out["header"] = comp.get("text") or ""
                ex = (comp.get("example") or {}).get("header_text") or []
                if ex:
                    out["samples"]["header"] = ex
            elif ctype == "BODY":
                out["body"] = comp.get("text") or ""
                ex = (comp.get("example") or {}).get("body_text") or []
                if ex:
                    out["samples"]["body"] = ex[0] if isinstance(ex[0], list) else ex
            elif ctype == "FOOTER":
                out["footer"] = comp.get("text") or ""
            elif ctype == "BUTTONS":
                out["buttons"] = []
                out["button_detail"] = []
                for b in comp.get("buttons") or []:
                    if isinstance(b, dict):
                        out["button_detail"].append(b)
                        out["buttons"].append(b.get("text", ""))
    return out


def _promo_scan(text_low: str):
    scan = text_low
    for phrase in FREE_EXCLUSIONS:
        scan = scan.replace(phrase, " ")
    score, hits = 0, []
    for pattern, weight, reason in PROMO_RULES:
        if re.search(pattern, scan):
            score += weight
            hits.append(reason)
    return min(score, 100), sorted(set(hits))


def suggest_clean_body(body: str) -> str:
    """Remove promotional sentences from a utility body (a starting point
    for the fix, not a rewrite). Returns '' if nothing clean remains."""
    sentences = re.split(r"(?<=[.!?।])\s+", body.strip())
    kept = []
    for s in sentences:
        score, _ = _promo_scan(s.lower())
        if score < 12:
            kept.append(s)
    return " ".join(kept).strip()


def check_template(tpl: dict) -> dict:
    """Check one template (simple or Meta components format).

    Returns {name, category, language, verdict, risk, promo_score,
    promo_hits, findings:[{severity,message,fix}], notes, suggested_body}.
    verdict: OK | CHECK | HIGH RISK. risk: 0-100 reclassification risk.
    """
    t = normalize_template(tpl)
    name, category = t["name"], t["category"]
    header, body, footer = t["header"], t["body"], t["footer"]
    buttons, detail = t["buttons"], t["button_detail"]
    button_text = " ".join(buttons)
    button_urls = " ".join(str(b.get("url", "")) for b in detail)
    full = "\n".join([header, body, footer, button_text, button_urls])
    low = full.lower()

    findings = []

    def add(severity, message, fix=""):
        findings.append({"severity": severity, "message": message, "fix": fix})

    promo_score, promo_hits = _promo_scan(low)
    has_transactional = any(re.search(p, low) for p in TRANSACTIONAL)
    risk, verdict = 0, "OK"

    # --- category verdict ----------------------------------------------
    if category == "utility":
        risk = promo_score
        if promo_score >= 30:
            verdict = "HIGH RISK"
            add("high",
                "Promotional language inside a UTILITY template: "
                + "; ".join(promo_hits)
                + ". Meta can reclassify this as MARKETING (7.5x cost in "
                  "India) or reject it.",
                "Remove the promotional line, or move it to a separate "
                "MARKETING template. Keep utility to the customer-action "
                "update only (order, payment, appointment, bill).")
        elif promo_score >= 12:
            verdict = "CHECK"
            add("medium",
                "Borderline promotional wording for a utility template: "
                + "; ".join(promo_hits)
                + ". A reviewer may read this as marketing.",
                "Make the wording plainly transactional — drop the "
                "offer/urgency words and keep only the update.")
        if not has_transactional and promo_score >= 12:
            risk = min(100, risk + 15)
            add("medium",
                "No clear link to a customer action (order, payment, "
                "appointment, bill...). Utility templates must relate to "
                "something the customer did or asked for.",
                "Tie the template to a real customer action, or label "
                "the category MARKETING.")
        if promo_score == 0 and has_transactional:
            add("info", "Reads as a genuine utility update tied to a "
                        "customer action.")
    elif category == "authentication":
        risk = promo_score
        if promo_score >= 12:
            verdict = "HIGH RISK"
            add("high",
                "Authentication templates may contain ONLY the one-time "
                "code and basic security text. Promotional wording found: "
                + "; ".join(promo_hits) + ".",
                "Remove the promotion entirely — keep only the code and a security line.")
        if "http" in low or "www." in low:
            verdict = "HIGH RISK"
            risk = max(risk, 60)
            add("high", "Authentication templates must not contain links.",
                "Remove the link.")
        if not re.search(r"\{\{\s*1\s*\}\}", body):
            verdict = "HIGH RISK"
            risk = max(risk, 50)
            add("high",
                "No {{1}} variable for the one-time code — an "
                "authentication template without a code variable will be "
                "rejected.",
                "Put {{1}} in the body where the code goes, e.g. "
                "'Your code is {{1}}. Do not share it.'")
        if verdict == "OK":
            add("info", "Clean authentication template.")
    elif category == "marketing":
        if promo_score == 0:
            add("low",
                "Labelled marketing but no promotional language found. If "
                "this is really a customer-action update, utility would "
                "cost 7.5x less in India.",
                "If this is a genuine update, try the UTILITY category — "
                "it saves on every message.")
        else:
            add("info", "Promotional language matches the marketing "
                        "category — honest labelling, no reclassification "
                        "surprise.")
        add("info", "Marketing templates need explicit opt-in. Never send "
                    "to users who have not opted in.")
    else:
        verdict = "CHECK"
        add("medium",
            f"Unknown category '{category}'. Use utility, marketing or "
            "authentication.",
            "Use a valid category: utility / marketing / authentication.")

    # --- sensitive-data asks (policy risk in any category) --------------
    for pattern, reason in SENSITIVE_ASK:
        if re.search(pattern, low):
            add("high",
                f"Template {reason} — Meta rejects templates that request "
                "sensitive identifiers, and it destroys customer trust.",
                "Remove this line. Never ask for sensitive details on WhatsApp.")
            verdict = "HIGH RISK"
            risk = max(risk, 60)

    # --- format checks (common Meta rejection reasons) ------------------
    if name and name != "(unnamed)" and not re.fullmatch(r"[a-z0-9_]{1,512}", name):
        add("medium",
            f"Template name '{name}' — Meta allows only lowercase letters, "
            "digits and underscores (max 512).",
            "Use a name like: order_shipped_update")
    if t["source_format"] == "meta-components" and not t["language"]:
        add("low", "No language code in the template JSON.",
            "Add a language code, e.g. \"en\" or \"hi\".")
    if len(body) > 1024:
        add("high", f"Body is {len(body)} characters; Meta's limit is 1024.",
            "Shorten the body — keep it within 1024 characters.")
    if not body.strip():
        add("high", "Body is empty.", "Write the body text.")
    if len(header) > 60:
        add("medium", f"Header is {len(header)} characters; Meta's limit is 60.",
            "Keep the header within 60 characters.")
    if len(footer) > 60:
        add("medium", f"Footer is {len(footer)} characters; Meta's limit is 60.",
            "Keep the footer within 60 characters.")
    header_vars = re.findall(r"\{\{[^}]*\}\}", header)
    if len(header_vars) > 1:
        add("medium", "Text header allows at most 1 variable.",
            "Keep only one {{1}} in the header; move the rest to the body.")
    if re.search(r"\{\{[^}]*\}\}", footer):
        add("medium", "Footer cannot contain variables.",
            "Remove the variable from the footer — keep fixed text.")
    if re.search(r"\*|_|~|`", header) and t["header_format"] == "TEXT":
        add("low", "Formatting characters (* _ ~ `) in the header — Meta "
                   "does not allow formatting in text headers.",
            "Keep the header as plain text.")

    # variables: braces, style mixing, sequence, position, density
    if body.count("{{") != body.count("}}"):
        add("high", "Mismatched {{ }} braces in the body.",
            "Close every {{n}} properly.")
    for inner in re.findall(r"\{\{([^}]*)\}\}", full):
        if inner != inner.strip() or re.search(r"[#$%]", inner):
            add("medium",
                f"Variable '{{{{{inner}}}}}' has spaces or #, $ or % inside "
                "the braces — Meta rejects this.",
                "Write variables like {{1}} — no spaces, no symbols.")
            break
    numbered = [int(v) for v in re.findall(r"\{\{\s*(\d+)\s*\}\}", full)]
    named = re.findall(r"\{\{\s*([a-z][a-z0-9_]*)\s*\}\}", full)
    if numbered and named:
        add("high", "Mixing numbered {{1}} and named {{name}} variables — "
                    "one template, one style.",
            "Pick one style: all {{1}}, {{2}} or all {{name}}.")
    if numbered:
        expected = list(range(1, max(numbered) + 1))
        if sorted(set(numbered)) != expected:
            add("high",
                f"Variables {sorted(set(numbered))} are not sequential "
                "from {{1}} — Meta rejects gaps.",
                "Renumber variables from {{1}} with no gaps.")
    if re.match(r"\s*\{\{", body) or re.search(r"\}\}\s*$", body.strip()):
        add("medium",
            "Body starts or ends with a variable — Meta commonly rejects "
            "this.",
            "Add fixed text before/after the variable, e.g. "
            "'Namaste {{1}}, ... dhanyavaad.'")
    if re.search(r"\}\}\s*\{\{", body):
        add("medium", "Two variables side by side with no text between — "
                      "Meta commonly rejects this.",
            "Put some words between the variables.")
    var_count = len(set(numbered)) + len(set(named))
    if var_count and len(body) / max(var_count, 1) < 15:
        add("low",
            f"{var_count} variables in a short body — Meta wants enough "
            "fixed text around variables.",
            "Add more fixed text or use fewer variables.")
    if var_count and t["source_format"] == "meta-components" \
            and not t["samples"].get("body"):
        add("medium",
            "No sample values (example.body_text) — Meta's reviewers need "
            "samples to judge the template, and missing samples are a "
            "common rejection reason.",
            "Give a sample value for every variable in example.body_text.")

    # links & buttons
    for s in SHORTENERS:
        if s in low:
            add("high",
                f"Shortened link ({s}) — Meta rejects URL shorteners in "
                "templates.",
                "Use your full domain, not a shortener.")
            if verdict == "OK":
                verdict = "CHECK"
            break
    if len(buttons) > 10:
        add("medium", f"{len(buttons)} buttons — Meta allows at most 10.",
            "Keep buttons to 10 or fewer.")
    url_btns = [b for b in detail if (b.get("type") or "").upper() == "URL"]
    phone_btns = [b for b in detail
                  if (b.get("type") or "").upper() == "PHONE_NUMBER"]
    copy_btns = [b for b in detail
                 if (b.get("type") or "").upper() == "COPY_CODE"]
    if len(url_btns) > 2:
        add("medium", f"{len(url_btns)} URL buttons — at most 2 allowed.",
            "Keep URL buttons to at most 2.")
    if len(phone_btns) > 1:
        add("medium", "More than 1 phone-number button — at most 1 allowed.",
            "Keep only one phone button.")
    if len(copy_btns) > 1:
        add("medium", "More than 1 copy-code button — at most 1 allowed.",
            "Keep only one copy-code button.")
    for b in detail:
        label = b.get("text") or ""
        if len(label) > 25:
            add("medium",
                f"Button label '{label}' is {len(label)} characters; "
                "Meta's limit is 25.",
                "Shorten the button label, e.g. 'Track order'.")
        url = str(b.get("url") or "")
        if len(url) > 2000:
            add("medium", "Button URL over 2000 characters.",
                "Shorten the URL.")
        if url and "{{" in url and not re.search(r"\{\{\s*\d+\s*\}\}$", url):
            add("low", "URL button variable should be at the very end of "
                       "the URL.",
                "Shape the URL like: https://example.com/track/{{1}}")

    caps_words = [w for w in re.findall(r"[A-Za-z]{4,}", body) if w.isupper()]
    if len(caps_words) >= 3:
        add("low", "Several ALL-CAPS words — reads as shouting/spam to "
                   "reviewers.", "Write in normal case.")
    if body.count("!") >= 3:
        add("low", "Many exclamation marks — spammy signal.",
            "One '!' is enough.")

    notes = [
        "Template messages can be sent any time to opted-in users; "
        "free-form replies need the 24-hour customer-service window "
        "(customer messaged you in the last 24h).",
    ]
    if category in ("marketing", "utility"):
        notes.append("Keep proof of opt-in for every recipient.")

    suggested = ""
    if category == "utility" and promo_score >= 12:
        suggested = suggest_clean_body(body)

    return {"name": name, "category": category, "language": t["language"],
            "verdict": verdict, "risk": risk, "promo_score": promo_score,
            "promo_hits": promo_hits, "findings": findings, "notes": notes,
            "suggested_body": suggested, "source_format": t["source_format"]}


def simulate_window(hours_since_user_message=None, opted_in=True,
                    category="utility") -> dict:
    """24-hour customer-service window + opt-in guidance (dry-run only)."""
    category = (category or "utility").lower()
    window_open = (hours_since_user_message is not None
                   and hours_since_user_message < 24)
    if not opted_in:
        return {"can_send_template": False, "can_send_freeform": False,
                "window_open": window_open,
                "guidance": "No opt-in = do not send. Get explicit opt-in "
                            "first (checkbox, keyword, or in-chat consent) "
                            "and keep proof. Sending without opt-in risks "
                            "blocks, reports and quality-rating drops."}
    if window_open:
        return {"can_send_template": True, "can_send_freeform": True,
                "window_open": True,
                "guidance": "24h window is OPEN (customer messaged you "
                            "within 24h): free-form replies are allowed "
                            "and billed as service messages (first 1,000/"
                            "month free). A template also works, but "
                            "free-form is usually cheaper and friendlier."}
    return {"can_send_template": True, "can_send_freeform": False,
            "window_open": False,
            "guidance": f"24h window is CLOSED: free-form messages will "
                        f"not deliver. Use an approved {category} template "
                        f"(opted-in users only). When the customer replies, "
                        f"the window reopens for 24h."}


def send_plan(count: int, category: str, opted_in=True,
              hours_since_user_message=None,
              bsp_fee: Decimal = Decimal("0")) -> dict:
    """Dry-run send plan: what would happen, what it would cost. Never sends."""
    window = simulate_window(hours_since_user_message, opted_in, category)
    c = cost(count, category, bsp_fee)
    alt = cost(count, "marketing" if category == "utility" else "utility",
               bsp_fee)
    return {"count": count, "category": category, "window": window,
            "cost": c, "alternative_cost": alt,
            "checklist": [
                "Template approved by Meta in this exact category",
                "Every recipient opted in, proof saved",
                "Variables filled with real values, samples match",
                "Quality rating checked (blocks/reports hurt limits)",
                "Budget approved for the GST-inclusive total below",
            ]}
