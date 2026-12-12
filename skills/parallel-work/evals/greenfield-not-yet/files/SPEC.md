# Toko Kopi Senja: online ordering

Goal: regulars order ahead from their phone and pick up at the counter.

## Areas

1. **Accounts**: sign in with a phone number and OTP; a profile with name and favourite order.
2. **Catalog**: menu with categories, prices in Rupiah, sold-out flags; an admin page to edit it.
3. **Checkout**: cart, QRIS payment, order status (received, being made, ready).

## Decisions so far

- One web app (stack not chosen yet), one PostgreSQL database.
- Orders belong to an account; order items point at catalog items.

Nothing is built yet.
