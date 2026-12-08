# API conventions in detail

Defaults for projects that have none. Where the project already has a convention, follow it.

## Contents
1. Naming
2. Requests and responses
3. Pagination, filtering, sorting
4. Errors and status codes
5. Idempotency
6. Long-running jobs
7. Webhooks
8. Versioning and deprecation
9. Caching and concurrency
10. Files

---

## 1. Naming

- Paths: plural nouns, lowercase, kebab-case: `/payment-methods`, `/orders/{orderId}/items`. No verbs (`/getOrders`, `/createUser`), no file extensions, no trailing slash.
- Path parameters named for what they are: `{orderId}`, not `{id}` when several IDs appear.
- Fields: one case per API. `camelCase` is the most common for JSON consumed by JS and mobile; `snake_case` is common in Python/Ruby/Laravel APIs. Never mix.
- Booleans read as yes/no questions: `isPaid`, `hasInvoice`. Timestamps end in `At` (`createdAt`, `paidAt`); dates in `On` or `Date`.
- Same concept, same name everywhere: if one endpoint says `customerId`, none says `buyerId` or `userId` for the same thing.

## 2. Requests and responses

- Return the resource after create and update, so clients do not need a second request.
- Wrap lists (`{"data": [...]}`); single resources may be bare objects or wrapped, consistently.
- `PATCH` with a JSON merge-patch body: fields present are set, `null` clears, absent fields are untouched. Document which fields are writable.
- Sparse fields (`?fields=id,status,total`) and expansion (`?expand=customer`) only when payload size or round trips are a real problem.
- Accept and return `application/json; charset=utf-8`. Text is UTF-8; names may contain any script.

## 3. Pagination, filtering, sorting

Cursor pagination:

```
GET /orders?limit=20&cursor=eyJjcmVhdGVkQXQiOiIyMDI2LTEyLTA4VDA3OjMwOjAwWiIsImlkIjoib3JkXzhmM2syIn0
-> { "data": [...], "nextCursor": "eyJ...", "hasMore": true }
```

- The cursor encodes the sort key plus a unique tie-breaker (`createdAt`, `id`); clients treat it as opaque. Query with `WHERE (created_at, id) < (:c_created_at, :c_id) ORDER BY created_at DESC, id DESC LIMIT :limit + 1`.
- Default `limit` 20, maximum 100; reject or clamp larger values and say which.
- Offset pagination (`?page=2&pageSize=50` with `total`) is fine for admin tables under a few thousand rows; deep offsets get slow and skip or repeat rows when data changes.
- Filters as plain params: `?status=PAID&status=SHIPPED` (repeat for OR), ranges as `createdAfter` / `createdBefore`, search as `?q=`.
- Sorting: `?sort=-createdAt,total` (minus for descending), only on indexed fields, from an allowlist.

## 4. Errors and status codes

| Situation | Status | `code` example |
|---|---|---|
| Body is not valid JSON | 400 | `MALFORMED_REQUEST` |
| Field fails validation | 422 | `VALIDATION_FAILED` + `errors[]` |
| Not signed in / token expired | 401 | `UNAUTHENTICATED` |
| Signed in, not allowed | 403 | `FORBIDDEN` |
| Resource missing, or the caller may not know it exists | 404 | `ORDER_NOT_FOUND` |
| State conflict (cancel a shipped order, duplicate in flight) | 409 | `ORDER_ALREADY_SHIPPED` |
| Precondition failed (stale `If-Match`) | 412 | `VERSION_MISMATCH` |
| Too many requests | 429 + `Retry-After` | `RATE_LIMITED` |
| Upstream (payment gateway) down or timed out | 502 / 503 / 504 | `PAYMENT_PROVIDER_UNAVAILABLE` |
| Bug | 500 | `INTERNAL_ERROR` (no details) |

Field errors carry `field` (a JSON pointer or dotted path for nested fields: `items[2].quantity`), a stable `code`, and a human `message`. Return all field errors at once, not one per request. Localised messages: clients choose by `Accept-Language` or map `code` to their own text.

## 5. Idempotency

For operations that must not run twice (create order, charge, refund, send WhatsApp message):

1. The client generates one key per intent (a UUID created when the user taps "Bayar", reused on every retry) and sends `Idempotency-Key: <key>`.
2. The server inserts `(key, account, request_hash, state='in_progress')` into a table with a unique constraint on `(account, key)`. A unique-violation means a duplicate: never check-then-insert.
3. Duplicate with the same `request_hash`: if finished, return the stored status and body; if still in progress, `409 Conflict` with `Retry-After`.
4. Duplicate with a different `request_hash`: `422` `IDEMPOTENCY_KEY_REUSED`.
5. After the operation: store `state='succeeded'` (or `failed`) and the response.
6. Calls to a provider have three outcomes: success, failure, and unknown (timeout). On unknown, ask the provider (status API) before retrying, using the provider's own idempotency or order ID.
7. Keep keys at least as long as the longest retry path (client retries, queue redelivery, provider webhooks): 24 hours is common; payments often keep them for days.

## 6. Long-running jobs

```
POST /exports            -> 202 Accepted, Location: /exports/exp_91a
GET  /exports/exp_91a    -> { "id": "exp_91a", "status": "RUNNING", "progress": 0.4 }
GET  /exports/exp_91a    -> { "status": "SUCCEEDED", "resultUrl": "https://...signed...", "expiresAt": "..." }
```

Statuses: `QUEUED`, `RUNNING`, `SUCCEEDED`, `FAILED` (with an error object), optionally `CANCELLED`. Offer a webhook for completion if clients are servers.

## 7. Webhooks

Sending:
- Body: `{ "id": "evt_...", "type": "order.paid", "createdAt": "...", "data": { ... } }`. Types are `resource.event` in past tense.
- Signature header: `X-Signature: t=<unix>,v1=<hex HMAC-SHA256 of "<t>.<raw body>">` with a per-endpoint secret; receivers reject timestamps older than 5 minutes and compare with a constant-time function.
- Delivery: at least once. Retry with exponential backoff for about 24 hours on non-2xx or timeout; let receivers see delivery attempts and replay events.
- Events may arrive out of order: include the resource's current state or version, or tell receivers to fetch it.

Receiving (Midtrans, Xendit, WhatsApp, Stripe):
- Verify the provider's signature or token before anything else; for payments, re-fetch the status from the provider's API before marking anything paid.
- Store the event ID with a unique constraint and skip duplicates.
- Return 2xx quickly; do the work in a queue.

## 8. Versioning and deprecation

- Prefer evolving one version additively. Clients must ignore unknown fields and tolerate new enum values; say so in the docs from day one.
- A breaking change that cannot be avoided: add the new field or endpoint alongside the old, return both, mark the old one `deprecated: true` in the spec and send `Deprecation: @<unix time>` and `Sunset: <HTTP date>` headers on responses that use it, log who still calls it, and remove it after the sunset date once usage is near zero.
- Mobile apps: old versions stay installed for a long time. Plan sunset periods in months, and consider a minimum-supported-version check that asks users to update.
- A new major version (`/v2`) only for a redesign; run both for a stated period and document the migration.

## 9. Caching and concurrency

- `ETag` on resources that are read often; `If-None-Match` gives `304`.
- Optimistic concurrency for edits that people make at the same time: return `ETag` (or a `version` field), require `If-Match` on `PATCH`, answer `412` when stale.
- `Cache-Control: no-store` on anything personal.

## 10. Files

- Uploads larger than a few MB: the API returns a pre-signed upload URL (`POST /uploads` -> `{ uploadUrl, fileId }`), the client uploads directly to storage, then references `fileId`.
- Validate type by content and cap size; store under generated names; serve through signed, expiring URLs.
