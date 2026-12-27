# Format limits & common rejection reasons

| Part | Limit |
|---|---|
| Template name | lowercase letters, digits, underscores; ≤512 chars |
| Header (text) | ≤60 chars, ≤1 variable, no formatting (* _ ~ `) |
| Body | ≤1024 chars; must not start/end with a variable; no two variables side by side; enough fixed text around variables |
| Footer | ≤60 chars, no variables |
| Buttons | ≤10 total; ≤2 URL, ≤1 phone, ≤1 copy-code; label ≤25 chars; URL ≤2000 chars, variable at the very end |
| Variables | sequential `{{1}} {{2}}` **or** consistently named `{{first_name}}` — never mixed; no gaps; no spaces or `# $ %` inside braces; braces must match |
| Samples | `example.body_text` (and header samples) required — reviewers judge with samples filled in |
| Links | full domain only — URL shorteners (bit.ly, tinyurl, …) are rejected |
| Content | never request OTP/PIN/card/password/Aadhaar; no threatening language; ALL-CAPS/exclamation spam reads badly to reviewers |

Authentication templates: code variable required, links forbidden,
promotional wording forbidden.

Passing every format rule is necessary, not sufficient — Meta also
judges meaning, category fit and policy.
