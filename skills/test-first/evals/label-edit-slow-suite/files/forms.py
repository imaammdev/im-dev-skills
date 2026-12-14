"""Form definitions, rendering and validation for the storefront."""
from html import escape

FORMS = {
    "/signup": {
        "title": "Daftar",
        "button": "Buat akun",
        "done": "Akun dibuat",
        "fields": [
            {"name": "full_name", "label": "Nama lengkap", "type": "text"},
            {"name": "email", "label": "Email", "type": "email"},
            {"name": "password", "label": "Kata sandi", "type": "password"},
        ],
    },
    "/login": {
        "title": "Masuk",
        "button": "Masuk",
        "done": "Selamat datang kembali",
        "fields": [
            {"name": "email", "label": "Email", "type": "email"},
            {"name": "password", "label": "Kata sandi", "type": "password"},
        ],
    },
    "/checkout": {
        "title": "Pembayaran",
        "button": "Bayar sekarang",
        "done": "Pesanan dibuat",
        "fields": [
            {"name": "address", "label": "Alamat pengiriman", "type": "text"},
            {"name": "phone", "label": "Nomor WhatsApp", "type": "tel"},
        ],
    },
    "/orders/track": {
        "title": "Lacak pesanan",
        "button": "Lacak",
        "done": "Pesanan sedang dikirim",
        "fields": [
            {"name": "order_id", "label": "Nomor pesanan", "type": "text"},
        ],
    },
}


def labels(path):
    return [field["label"] for field in FORMS[path]["fields"]]


def render(path, errors=None):
    form = FORMS[path]
    errors = errors or {}
    rows = []
    for field in form["fields"]:
        field_id = "f-" + field["name"]
        rows.append('<label for="%s">%s</label>' % (field_id, escape(field["label"])))
        rows.append('<input id="%s" name="%s" type="%s" required>' % (field_id, field["name"], field["type"]))
        if field["name"] in errors:
            rows.append('<p class="error">%s</p>' % escape(errors[field["name"]]))
    return '<h1>%s</h1>\n<form method="post" action="%s">\n%s\n<button>%s</button>\n</form>' % (
        escape(form["title"]), path, "\n".join(rows), escape(form["button"]))


def submit(path, data):
    form = FORMS[path]
    errors = {}
    for field in form["fields"]:
        value = (data.get(field["name"]) or "").strip()
        if not value:
            errors[field["name"]] = "%s wajib diisi" % field["label"]
        elif field["type"] == "email" and "@" not in value:
            errors[field["name"]] = "%s tidak valid" % field["label"]
    if errors:
        return render(path, errors)
    return "<h1>%s</h1>" % escape(form["done"])
