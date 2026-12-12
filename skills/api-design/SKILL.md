---
name: api-design
description: Design and change HTTP/JSON APIs that clients can rely on for years. Use when adding or changing endpoints, designing a backend for a web or mobile app, writing or reviewing an OpenAPI spec, adding webhooks, renaming or removing fields, or asked how an API should look, even for "add an endpoint for X". Covers contract first, one error format, pagination, idempotent creates and payments, changes that do not break clients, and Rupiah, time and phone formats.
---

# api-design

An API is a promise to code you do not control: a mobile app version that will not update for a year, a partner's integration, a script someone wrote once. Every field name, status code and error shape that clients can observe becomes something they depend on (Hyrum's law), so the cheap moment to get it right is before the first client ships. Agents tend to add endpoints one at a time, each with its own naming, error shape and pagination, and to "clean up" a field name without noticing it breaks every installed app.

**Size it to the stage.** What decides is who already calls the API (section 1 finds out):

- **Nobody yet** (a contract being designed, or a pre-launch app whose only client lives in the same repository): sections 2 to 9 are the work, and this is the cheap moment for them. Section 10 does not apply: rename and reshape freely and change the client in the same commit, with no versions and no deprecation period.
- **Clients you cannot update at will** (installed mobile versions, partners, public users): everything, and section 10 on every change.

## 1. Read the API that exists

Before designing anything, find out what the project already does and match it:

- Where the contract lives: an OpenAPI file (`openapi.yaml`, `docs/api/`), framework schemas (FastAPI/Pydantic, Laravel resources and form requests, NestJS DTOs, Zod), or only the handlers.
- The conventions in use: URL style (`/api/v1/orders`), field case (`camelCase` or `snake_case`), the error body, the pagination shape, auth, ID format, timestamp format, money format.
- Who the clients are: your own web app only (you can change both sides together), a mobile app (old versions stay installed), or third parties (you cannot coordinate at all).

Consistency beats your preference: a new endpoint in a `snake_case` API with `{"error": {"code", "message"}}` bodies uses those, even if this skill shows something else. Where the project has no convention yet, use the defaults below and write them down.

## 2. Contract first

Write or update the contract before the code: resources, operations, request and response schemas, errors, auth. In a project with an OpenAPI file, edit it in the same change as the handlers; in one without, put the shapes in the framework's schema types and describe them in the PR. Then check it:

```bash
python3 <this skill's folder>/scripts/lint_openapi.py openapi.yaml                 # conventions and gaps
python3 <this skill's folder>/scripts/lint_openapi.py --breaking old.yaml new.yaml # what would break clients
```

YAML specs need PyYAML (`pip install pyyaml`); JSON specs do not. `assets/openapi.template.yaml` is a small starting spec with the shared pieces (error schema, pagination, security, a list and a create endpoint).

## 3. Resources and methods

- Resources are plural nouns: `GET /orders`, `POST /orders`, `GET /orders/{orderId}`, `PATCH /orders/{orderId}`, `DELETE /orders/{orderId}`; sub-resources for ownership (`/orders/{orderId}/items`). Lowercase, kebab-case paths.
- Actions that are not CRUD become a sub-resource or a clearly named action: `POST /orders/{orderId}/cancellation` or `POST /orders/{orderId}:cancel`; pick one style per API.
- `GET` never changes anything. `PUT` replaces, `PATCH` updates the fields sent. `POST` creates or starts something.
- Status codes: `200` OK with body, `201` created (with `Location` and the created resource), `202` accepted for work that continues in the background, `204` no body; `400` malformed, `401` not signed in, `403` not allowed, `404` not found (also for resources the caller may not know exist), `409` conflict with current state, `422` valid JSON that fails validation, `429` rate limited (with `Retry-After`); `500` only for real server faults. Never `200` with `{"success": false}`.

## 4. One error format

Every error from every endpoint has the same shape. Default: RFC 9457 problem details, extended with a stable code and field errors:

```json
{
  "type": "https://api.example.com/errors/validation",
  "title": "Some fields are invalid",
  "status": 422,
  "code": "VALIDATION_FAILED",
  "errors": [
    { "field": "phone", "code": "INVALID_FORMAT", "message": "Use a phone number like 0812-3456-7890" }
  ],
  "requestId": "req_01J..."
}
```

`code` values are part of the contract (clients branch on them); `message` is for people and may change or be translated. Do not leak stack traces, SQL or internal IDs. Include a request ID that also appears in the server logs.

## 5. Validate at the boundary

Parse every request body, query and path parameter against a schema at the edge (Pydantic, Zod, Laravel FormRequest, Joi) and use only the parsed result inside; reject unknown fields on writes, or ignore them, consistently. Validate third-party responses and webhooks the same way: they are input too. Do not re-validate between your own internal functions.

## 6. Data formats

- **Money**: integers in the smallest unit the currency uses, with the currency stated: `{"amount": 149000, "currency": "IDR"}`. Rupiah has no cents in practice, so the integer is whole Rupiah; never floats, never formatted strings like `"Rp149.000"` (formatting is the client's job).
- **Time**: ISO 8601 with an offset, stored and returned in UTC (`2026-12-08T07:30:00Z`); dates without time as `2026-12-08`. Let clients show WIB/WITA/WIT.
- **Phone**: E.164 (`+6281234567890`); accept `08…` input and normalise.
- **IDs**: opaque strings (`"ord_8f3k2"`, UUID/ULID), not auto-increment integers that reveal volume and invite enumeration.
- **Enums**: one case style per API (`"PAID"` or `"paid"`), documented, and clients must tolerate new values.
- **Nulls**: decide once whether absent fields are omitted or `null`, and keep to it.

## 7. Lists

Every list endpoint is paginated from day one and returns an object, not a bare array, so metadata can be added later:

```json
{ "data": [ ... ], "nextCursor": "eyJpZCI6...", "hasMore": true }
```

Cursor pagination for feeds and anything large or changing; offset (`page`, `pageSize`, `total`) only for small admin tables. Cap the page size. Filtering with plain query params (`?status=PAID&createdAfter=2026-12-01`), sorting with `?sort=-createdAt`. Details and examples: `references/conventions.md`.

## 8. Retries, money and slow work

- **Idempotency**: anything that creates an order, charges, sends a message or otherwise must not happen twice accepts an `Idempotency-Key` header. Claim the key atomically (a unique constraint), store the response and return it for retries, reject the same key with a different body (`422`), and answer an in-flight duplicate with `409`. `references/conventions.md` §5 has the full pattern.
- **Long-running work** (exports, imports, report generation): `202 Accepted` with a job resource (`GET /exports/{id}` with `status` and a result URL when done), not a request that hangs for a minute.
- **Webhooks you send**: sign the body (HMAC-SHA256 with a per-client secret, a timestamp in the signature to stop replays), give each event a unique ID clients can dedupe on, retry with backoff, document the event types and payloads like any endpoint. **Webhooks you receive** (Midtrans, Xendit, WhatsApp): verify the signature, process each event ID once, and respond fast, doing slow work in a queue.

## 9. Auth and limits

Every endpoint states who may call it. Authorise the specific resource, not just "signed in" (`GET /orders/{id}` checks the order belongs to the caller; the `security-audit` skill covers this). Rate-limit by account and IP, return `429` with `Retry-After`, and protect the expensive endpoints (login, OTP, search, exports, AI calls) first.

## 10. Changing an API without breaking clients

Additive changes are safe: a new endpoint, a new optional request field, a new response field, a new enum value (if clients were told to tolerate them). These break clients:

- removing or renaming a field or endpoint; changing a field's type or format; no longer accepting an enum value clients send (and adding a response enum value, for clients not written to tolerate unknown values);
- making an optional request field required, or adding a required one;
- changing status codes, error codes, defaults, pagination or auth for an existing endpoint.

To make such a change: add the new thing next to the old one, ship both, mark the old one deprecated (in the spec, and with `Deprecation` and `Sunset` headers), tell clients, watch usage, and remove it only after the sunset date and when usage is gone. Run `lint_openapi.py --breaking` on every change to a published API. Use a new version (`/v2`) only for a redesign too large to do additively; then run both versions for a stated period.

When asked to make a breaking change, say plainly what it breaks and for whom (installed mobile versions, partners), propose the additive path, and do the breaking version only if the user confirms the clients can move together.

## 11. Hand over

Summarise the contract change (endpoints added or changed, with example requests and responses), whether it is backwards compatible (and the `--breaking` result), what clients need to do, and anything left open (auth rules, rate limits, retention of idempotency keys). Update the API docs or spec in the same change.
