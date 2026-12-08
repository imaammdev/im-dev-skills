"""Kedai Batik Sari API (Flask). Auth middleware sets g.customer for bearer-token requests."""
from flask import Flask, g, jsonify, request

from db import db
from auth import require_customer

app = Flask(__name__)


def error(status, code, message, fields=None):
    body = {"error": {"code": code, "message": message}}
    if fields:
        body["error"]["fields"] = fields
    return jsonify(body), status


@app.get("/v1/products")
def list_products():
    try:
        page = int(request.args.get("page", 1))
        per_page = min(int(request.args.get("per_page", 20)), 50)
    except ValueError:
        return error(422, "validation_failed", "page and per_page must be numbers")
    q = db.products.query(category=request.args.get("category"))
    return jsonify({"data": q.page(page, per_page), "meta": {"page": page, "per_page": per_page, "total": q.count()}})


@app.get("/v1/products/<product_id>")
def get_product(product_id):
    p = db.products.get(product_id)
    if not p:
        return error(404, "product_not_found", "Product not found")
    return jsonify(p)
