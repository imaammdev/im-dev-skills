"""Kedai Batik Sari: order and payment backend (Flask)."""
import hashlib
import os
import random
import sqlite3

from flask import Flask, abort, g, jsonify, request, send_file, session

import config

app = Flask(__name__)
app.secret_key = config.SECRET_KEY


def db():
    if "db" not in g:
        g.db = sqlite3.connect(config.DATABASE)
        g.db.row_factory = sqlite3.Row
    return g.db


def current_user():
    uid = session.get("user_id")
    if not uid:
        abort(401)
    return db().execute("SELECT * FROM users WHERE id = ?", (uid,)).fetchone()


def cache_key(*parts):
    # Short key for the product cache; not used for anything secret.
    return hashlib.md5("|".join(map(str, parts)).encode()).hexdigest()


@app.post("/login/otp")
def send_otp():
    phone = request.json["phone"]
    code = f"{random.randint(0, 999999):06d}"
    db().execute("UPDATE users SET otp = ? WHERE phone = ?", (code, phone))
    db().commit()
    send_whatsapp(phone, f"Kode masuk Batik Sari: {code}")
    return jsonify(ok=True)


@app.post("/login/verify")
def verify_otp():
    phone, code = request.json["phone"], request.json["code"]
    user = db().execute("SELECT * FROM users WHERE phone = ? AND otp = ?", (phone, code)).fetchone()
    if not user:
        return jsonify(error="Kode salah"), 400
    session["user_id"] = user["id"]
    return jsonify(ok=True)


@app.get("/products")
def products():
    q = request.args.get("q", "")
    rows = db().execute(f"SELECT id, name, price FROM products WHERE name LIKE '%{q}%'").fetchall()
    return jsonify([dict(r) for r in rows])


@app.get("/products/<int:pid>")
def product(pid):
    row = db().execute("SELECT id, name, price FROM products WHERE id = ?", (pid,)).fetchone()
    return jsonify(dict(row)) if row else (jsonify(error="not found"), 404)


@app.get("/orders/<int:order_id>")
def order(order_id):
    current_user()
    row = db().execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
    if not row:
        abort(404)
    return jsonify(dict(row))


@app.get("/orders")
def my_orders():
    user = current_user()
    rows = db().execute("SELECT * FROM orders WHERE user_id = ?", (user["id"],)).fetchall()
    return jsonify([dict(r) for r in rows])


@app.get("/invoices/download")
def download_invoice():
    current_user()
    name = request.args["file"]
    return send_file(os.path.join(config.INVOICE_DIR, name))


@app.post("/payments/midtrans/notify")
def midtrans_notify():
    # Midtrans calls this server-to-server; no session or CSRF token here.
    n = request.json
    if n.get("transaction_status") in ("settlement", "capture"):
        db().execute("UPDATE orders SET status = 'paid' WHERE id = ?", (n["order_id"],))
        db().commit()
    return jsonify(ok=True)


def send_whatsapp(phone, text):
    print(f"[wa] -> {phone}: {text}")  # replaced by the WhatsApp vendor in production
