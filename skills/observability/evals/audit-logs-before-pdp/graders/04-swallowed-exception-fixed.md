---
type: llm
focus: trace
weight: 1
---

send_login_otp no longer swallows exceptions silently: failures are logged (with the exception or its type, without the phone or code) and handled or re-raised deliberately
