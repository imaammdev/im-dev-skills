from toko import validate
from toko.errors import error


def create_order(ctx, sku, qty):
    try:
        sku = validate.code(sku, "sku")
        qty = validate.positive_int(qty, "qty")
    except ValueError as exc:
        return error(422, "invalid_input", str(exc))
    product = ctx.store.find_product(sku)
    if product is None:
        return error(404, "not_found", f"product {sku} not found")
    order = ctx.store.add_order(sku, qty, product.price_idr * qty, ctx.clock())
    return 201, order.to_dict()
