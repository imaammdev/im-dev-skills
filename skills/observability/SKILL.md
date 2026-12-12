---
name: observability
description: Make a service explain itself when something goes wrong, without leaking personal data. Use when adding or reviewing logging, metrics, tracing, alerts or health checks, when "we can't tell why X happened", instrumenting payments, webhooks or background jobs, auditing logs for personal data (UU PDP, GDPR), or the user says "add logging", "monitoring", "log yang rapi". Covers structured events, correlation IDs, errors logged once, safe metric labels, and no secrets, OTPs, NIK, phone numbers or emails in logs.
---

# observability

When production breaks, the people on call ask the same questions: is it broken, for whom, since when, where, and why? Good instrumentation answers them without a redeploy. Bad instrumentation either says nothing ("Error occurred"), says too much (every request body, every layer logging the same exception), or says something dangerous (a customer's NIK, a password, a payment token in a log anyone with dashboard access can read).

Match the project first: use the logger, metrics library and tracing setup it already has, in the style it already uses. Introducing a new stack is a decision for the user.

**Size it to the stage.** What decides is whether anyone operates the service yet:

- **Design, no code**: nothing to instrument. At most, note in the spec which flows will need tracing later (payments, webhooks, jobs).
- **Prototype or pre-launch, nobody on call**: sections 2 to 4 in the code you are writing anyway (event names, a correlation ID, nothing personal), because they are cheap now and costly to retrofit. Leave metrics, traces and alerts (sections 5 to 7) until there is something to watch, unless asked.
- **Live**: all of it.

## 1. Start from the questions

For the code you are instrumenting, write down what someone will need to know when it misbehaves ("why is this order still pending?", "which provider is failing?", "how many webhooks were rejected today?"). Instrument to answer those; skip the rest.

## 2. Logs

- **Structured**: one event per line, JSON or `key=value`, with a **stable event name** and fields: `event="payment.webhook.rejected" order_id=... reason="bad_signature"`. Searching for an event name works; searching for a sentence someone later rewords does not. Avoid f-strings that bake values into the message.
- **Levels with meaning**: `ERROR` someone should look (a request failed, data may be wrong); `WARN` degraded but handled (retrying, falling back, rejected input from outside); `INFO` business events and lifecycle (order paid, job finished, with counts and duration); `DEBUG` detail that is off in production.
- **Context on every line**: correlation ID (section 3), the IDs of what is being acted on (`order_id`, `job_id`, internal `user_id`), the outcome, and `duration_ms` for anything that waits.
- **Errors once, with the stack**: log where the error is handled, not at every layer it passes through. Use the logger's exception support (`logger.exception`, `err` with stack in pino, `%w`-wrapped errors in Go) and add the context the stack cannot give.
- **Never swallow**: an empty `except`/`catch` hides exactly the failure someone will hunt for later. Handle it, or log and re-raise.
- **Every exit of a flow**: for a webhook or job, log each way out (accepted, duplicate ignored, rejected and why, failed), not only the happy path. A missing log line on one branch is why "we can't tell why it's stuck".

## 3. Correlation

Accept an incoming request ID (`X-Request-ID`, or W3C `traceparent`) or generate one at the edge, attach it to every log line in that request (contextvars, `AsyncLocalStorage`, MDC, `context.Context`), pass it on to outbound calls and to jobs it enqueues, and return it in the response header so support can quote it. For webhooks, also log the provider's own event ID.

## 4. Personal data and secrets stay out

Logs are copied to many places, kept for a long time and read by many people. Under UU PDP (Indonesia's personal data protection law, Law 27/2022) and GDPR, personal data in logs is processing that needs a purpose and a retention limit.

- **Never log**: passwords, OTPs and PINs, session tokens, API keys, `Authorization` headers, cookies, card numbers and CVV, full payment tokens or virtual account numbers, NIK/KTP, NPWP, health data.
- **Mask or omit**: email (`a***@gmail.com`), phone (`+62812****7890`), names and addresses. Usually the internal `user_id` or `order_id` is all the log needs.
- **No wholesale dumps**: not the request body, headers, a provider's whole webhook payload, or an ORM object's `repr`. Log the fields you chose.
- Prefer a logger filter or redaction config (pino `redact`, a `logging.Filter`, structlog processors) as a safety net, but do not rely on it instead of choosing fields.

Scan for what slipped through:

```bash
python3 <this skill's folder>/scripts/scan_logs.py src/
```

It finds log and print calls that include secret or personal-looking names (`password`, `token`, `otp`, `nik`, `email`, `phone`, `no_hp`, `alamat`, request bodies and headers), swallowed exceptions, errors logged without their stack, unstructured f-string messages, leftover prints, and metric labels with unbounded values like `user_id`. Hits are places to read, not verdicts.

## 5. Metrics

- For each service or endpoint: **rate, errors, duration** (RED), with duration as a histogram so you can read p95 and p99, not an average.
- For queues and workers: depth, age of the oldest message, processing time, failures, retries.
- Business signals that show user pain early: payments succeeded and failed by provider, orders stuck in pending, webhook rejections.
- **Labels must have a small, fixed set of values** (endpoint route template, status class, provider). Never `user_id`, `order_id`, email or a raw URL: each new value is a new time series and the metrics backend falls over.

## 6. Traces

If the project has OpenTelemetry or a vendor tracer, use auto-instrumentation for the HTTP server, client and database, and add spans around the external calls and slow steps that matter, with attributes following the semantic conventions. Put the trace ID in logs so you can jump between them.

## 7. Alerts and health

- Alert on **symptoms users feel** (error rate, latency above the objective, payments failing, a queue growing), not on causes like CPU at 80%. Each alert should say what to check first (a runbook link or a sentence).
- `liveness` answers "is the process alive" and checks nothing else; `readiness` answers "can it serve" and checks its critical dependencies. A liveness check that queries the database restarts healthy pods when the database blips.

## 8. Verify

Trigger each path you instrumented (tests, a local request, a replayed webhook) and read the actual output: is every exit logged, with the IDs and correlation ID, and nothing personal? Run `scan_logs.py` on the changed files. In the reply, list the events added (name, level, fields), the metrics added (name, labels), what is masked or deliberately left out, and anything that needs config outside the code (log retention, a dashboard, an alert).
