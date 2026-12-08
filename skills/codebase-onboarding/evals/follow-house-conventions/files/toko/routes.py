import re

from toko.errors import error
from toko.handlers import orders, products

ROUTES = [
    ("GET", re.compile(r"^/products/(?P<sku>[^/]+)$"), products.get_product),
    ("POST", re.compile(r"^/orders$"), orders.create_order),
]


def dispatch(ctx, method, path, body=None):
    for route_method, pattern, handler in ROUTES:
        m = pattern.match(path)
        if m and route_method == method:
            return handler(ctx, **m.groupdict(), **(body or {}))
    return error(404, "not_found", "no such endpoint")
