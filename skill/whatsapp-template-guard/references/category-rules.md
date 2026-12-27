# Category rules — utility vs marketing vs authentication

Meta reviews every template and can **reclassify** it. A utility template
that reads as promotional becomes marketing — in India, 7.5x the price
(₹0.8631 vs ₹0.115 per delivered message) — or gets rejected.

## Utility — tied to a customer action
Order confirmed/shipped/delivered · payment receipt or due reminder ·
appointment/booking reminder · bill/invoice ready · refund processed ·
ticket confirmation · service visit update.

Test: *did the customer do or ask for something that this message is
about?* If not, it is probably not utility.

## Marketing — anything selling, even politely
Discount/offer/sale/coupon/cashback · urgency ("hurry", "jaldi karo",
"sirf aaj", "आज ही") · freebie ("free consultation", "muft") ·
new collection / new launch announcement · win-back ("we miss you",
"wapas aaiye") · abandoned-cart nudge · back-in-stock / price-drop
alert · festival promotion. Meta counts announcements, win-backs and
cart nudges as marketing **even without discount words**.

Trap examples (all marketing wearing a utility label):
- "Your order is confirmed. Also, 50% off today only!"
- "Namaste {{1}}, payment mil gaya. Jaldi karo, sirf aaj special price!"
- "Your package was delivered. Check our new collection!"
- "Appointment reminder — book a free consultation now, limited time!"

Fix pattern: utility keeps only the update; the promotion goes in its
own marketing template, sent only to opted-in users.

## Authentication — code only
One-time code in `{{1}}`, basic security text ("Do not share this
code"), no links, no promotion, no extra content.

## Hindi / Hinglish / Devanagari signals
Promotional: jaldi, sirf aaj, aaj hi, muft, chhoot, dhamaka, sasta,
mauka haath se mat jaane do, आज ही, सिर्फ आज, छूट, ऑफर, सेल, मुफ्त,
जल्दी, खरीदें, इनाम.
Not promotional by themselves: "reschedule free of charge", "toll free",
delivery-partner code handover ("share code {{3}} with the delivery
partner").
