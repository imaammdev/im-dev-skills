# Toko Sari storefront

Server-rendered forms for a small shop: sign-up, sign-in, checkout and order tracking.

## Tests

| Command | What it runs | Time |
|---|---|---|
| `make test` | unit tests in `tests/unit` | about a second |
| `make e2e` | every journey in `tests/e2e`, through the browser | about four minutes |
| `make check` | both | about four minutes |

CI runs `make check` on every pull request (`.github/workflows/ci.yml`). One journey on its own: `python3 -m unittest tests.e2e.test_signup_journey`.

`tests/e2e/browser.py` stands in for a real browser in this repository: each page load takes as long as one would.
