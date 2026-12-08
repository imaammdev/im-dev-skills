import re

_CODE = re.compile(r"^[A-Z0-9-]{3,20}$")


def code(raw, what="code"):
    """Normalize a SKU or voucher-style code: trimmed, upper-case, 3-20 of A-Z, 0-9 and '-'."""
    value = (raw or "").strip().upper()
    if not _CODE.match(value):
        raise ValueError(f"{what} must be 3-20 letters, digits or '-'")
    return value


def positive_int(raw, what):
    try:
        value = int(raw)
    except (TypeError, ValueError):
        raise ValueError(f"{what} must be a whole number") from None
    if value <= 0:
        raise ValueError(f"{what} must be positive")
    return value
