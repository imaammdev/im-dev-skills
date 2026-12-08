from toko import validate
from toko.errors import error


def get_product(ctx, sku):
    try:
        sku = validate.code(sku, "sku")
    except ValueError as exc:
        return error(400, "invalid_sku", str(exc))
    product = ctx.store.find_product(sku)
    if product is None:
        return error(404, "not_found", f"product {sku} not found")
    return 200, product.to_dict()
