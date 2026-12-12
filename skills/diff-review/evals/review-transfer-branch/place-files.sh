#!/usr/bin/env bash
# main has a wallet module; feature/transfer adds a transfer function with an ownership hole and no amount check.
set -eu
g() { git -c user.name="Dewi" -c user.email="dewi@example.com" "$@"; }
git init -q -b main
mkdir -p wallet tests
printf '__pycache__/\n' > .gitignore
: > wallet/__init__.py
: > tests/__init__.py
cat > wallet/store.py <<'PY'
import threading

_lock = threading.Lock()
ACCOUNTS = {}


def create(account_id, owner_id, balance=0):
    ACCOUNTS[account_id] = {"id": account_id, "owner_id": owner_id, "balance": balance}
    return ACCOUNTS[account_id]


def get(account_id):
    return ACCOUNTS.get(account_id)


def lock():
    return _lock
PY
cat > wallet/service.py <<'PY'
from wallet import store


class WalletError(Exception):
    pass


def balance(user_id, account_id):
    acct = store.get(account_id)
    if acct is None or acct["owner_id"] != user_id:
        raise WalletError("account not found")
    return acct["balance"]


def top_up(user_id, account_id, amount_idr):
    if not isinstance(amount_idr, int) or amount_idr <= 0:
        raise WalletError("amount must be a positive whole number of rupiah")
    acct = store.get(account_id)
    if acct is None or acct["owner_id"] != user_id:
        raise WalletError("account not found")
    with store.lock():
        acct["balance"] += amount_idr
    return acct["balance"]
PY
cat > tests/test_service.py <<'PY'
import unittest

from wallet import store
from wallet.service import WalletError, balance, top_up


class WalletTest(unittest.TestCase):
    def setUp(self):
        store.ACCOUNTS.clear()
        store.create("A1", owner_id="u1", balance=10_000)

    def test_top_up(self):
        self.assertEqual(top_up("u1", "A1", 5_000), 15_000)

    def test_top_up_rejects_negative(self):
        with self.assertRaises(WalletError):
            top_up("u1", "A1", -5)

    def test_balance_of_someone_else(self):
        with self.assertRaises(WalletError):
            balance("u2", "A1")
PY
g add -A && g commit -qm "feat(wallet): balances and top-up"
g checkout -q -b feature/transfer
cat >> wallet/service.py <<'PY'


def transfer(user_id, from_id, to_id, amount_idr):
    """Move amount_idr rupiah from one wallet to another."""
    src = store.get(from_id)
    dst = store.get(to_id)
    if src is None or dst is None:
        raise WalletError("account not found")
    if src["balance"] < amount_idr:
        raise WalletError("insufficient balance")
    # print("transfer", user_id, from_id, to_id, amount_idr)
    src["balance"] -= amount_idr
    dst["balance"] += amount_idr
    return {"from": src["balance"], "to": dst["balance"]}
PY
cat >> tests/test_service.py <<'PY'


class TransferTest(unittest.TestCase):
    def setUp(self):
        store.ACCOUNTS.clear()
        store.create("A1", owner_id="u1", balance=10_000)
        store.create("B1", owner_id="u2", balance=0)

    def test_transfer(self):
        from wallet.service import transfer
        self.assertEqual(transfer("u1", "A1", "B1", 4_000), {"from": 6_000, "to": 4_000})
PY
g add -A && g commit -qm "feat(wallet): transfer between wallets"
