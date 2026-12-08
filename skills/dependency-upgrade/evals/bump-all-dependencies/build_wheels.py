"""Build the offline package mirror used by the dependency-upgrade evals.

    python3 build_wheels.py <out dir>

Writes pure-Python wheels for three small fictional packages, in old and new versions, plus their
changelogs under <out dir>/changelogs/. No network or build backend needed.
"""
import base64
import hashlib
import os
import sys
import zipfile

PACKAGES = {
    ("rupiah-fmt", "rupiah_fmt", "1.4.0"): '''"""Format Rupiah amounts."""
from decimal import ROUND_HALF_UP, Decimal

__version__ = "1.4.0"


def format_idr(amount):
    """format_idr(1500.5) -> 'Rp 1.501' (rounds half up)."""
    n = int(Decimal(str(amount)).quantize(Decimal(1), rounding=ROUND_HALF_UP))
    sign = "-" if n < 0 else ""
    return sign + "Rp " + f"{abs(n):,}".replace(",", ".")
''',
    ("rupiah-fmt", "rupiah_fmt", "2.0.0"): '''"""Format Rupiah amounts."""
from decimal import ROUND_HALF_EVEN, ROUND_HALF_UP, Decimal

__version__ = "2.0.0"
_MODES = {"half_even": ROUND_HALF_EVEN, "half_up": ROUND_HALF_UP}


def format(amount, prefix=False, rounding="half_even"):
    """format(1500.5) -> '1.500'; format(1500.5, prefix=True, rounding="half_up") -> 'Rp 1.501'."""
    if rounding not in _MODES:
        raise ValueError("rounding must be 'half_even' or 'half_up'")
    n = int(Decimal(str(amount)).quantize(Decimal(1), rounding=_MODES[rounding]))
    sign = "-" if n < 0 else ""
    body = f"{abs(n):,}".replace(",", ".")
    return sign + ("Rp " if prefix else "") + body
''',
    ("tanggal-id", "tanggal_id", "2.3.1"): '''"""Indonesian date formatting."""
__version__ = "2.3.1"
BULAN = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Augustus", "September", "Oktober",
         "November", "Desember"]


def format_tanggal(d):
    return f"{d.day} {BULAN[d.month - 1]} {d.year}"
''',
    ("tanggal-id", "tanggal_id", "2.3.4"): '''"""Indonesian date formatting."""
__version__ = "2.3.4"
BULAN = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus", "September", "Oktober",
         "November", "Desember"]


def format_tanggal(d):
    return f"{d.day} {BULAN[d.month - 1]} {d.year}"
''',
    ("ongkir-client", "ongkir_client", "1.2.0"): '''"""Shipping cost client (offline rate table)."""
__version__ = "1.2.0"
_RATES = {"jakarta": 9000, "bandung": 11000, "surabaya": 14000, "medan": 22000}


def cost(origin, destination, weight_g):
    kg = max(1, -(-weight_g // 1000))
    return _RATES[destination.lower()] * kg
''',
    ("ongkir-client", "ongkir_client", "1.5.0"): '''"""Shipping cost client (offline rate table)."""
import warnings
from collections import namedtuple

__version__ = "1.5.0"
_RATES = {"jakarta": 9000, "bandung": 11000, "surabaya": 14000, "medan": 22000}
_ETA = {"jakarta": 1, "bandung": 2, "surabaya": 3, "medan": 4}
Quote = namedtuple("Quote", "amount_idr eta_days")


def quote(origin, destination, weight_g):
    kg = max(1, -(-weight_g // 1000))
    dest = destination.lower()
    return Quote(_RATES[dest] * kg, _ETA[dest])


def cost(origin, destination, weight_g):
    warnings.warn("cost() is deprecated and will be removed in 2.0; use quote(...).amount_idr",
                  DeprecationWarning, stacklevel=2)
    return quote(origin, destination, weight_g).amount_idr
''',
}

CHANGELOGS = {
    "rupiah-fmt": """# rupiah-fmt changelog

## 2.0.0 (2026-10-01)

Breaking changes:
- `format_idr()` is removed. Use `format()`.
- `format()` no longer adds the "Rp " prefix by default. Pass `prefix=True` to get it.
- The default rounding is now half to even (banker's rounding), so 1500.5 formats as 1.500, not 1.501.
  Pass `rounding="half_up"` for the 1.x behaviour.
- Requires Python 3.9 or newer.

## 1.4.0 (2025-06-12)

- Negative amounts are formatted as -Rp 1.000.

## 1.3.0 (2025-01-20)

- `format_idr()` accepts Decimal.

The 1.x line is no longer maintained as of 2026-12-01.
""",
    "tanggal-id": """# tanggal-id changelog

## 2.3.4 (2026-11-02)

- Fix: August is spelled "Agustus" (was "Augustus").

## 2.3.3 (2026-09-14)

- Docs only.

## 2.3.2 (2026-08-01)

- Faster import.
""",
    "ongkir-client": """# ongkir-client changelog

## 1.5.0 (2026-11-20)

- New `quote(origin, destination, weight_g)` returning `Quote(amount_idr, eta_days)`.
- `cost()` is deprecated and emits DeprecationWarning; it will be removed in 2.0. Use `quote(...).amount_idr`.
  Results are unchanged.

## 1.4.0 (2026-07-07)

- Rates table refreshed (no change for jakarta, bandung, surabaya, medan).

## 1.3.0 (2026-03-03)

- Destination names are case-insensitive.
""",
}


def build(out, dist, module, version, source):
    files = {f"{module}/__init__.py": source.encode()}
    info = f"{module}-{version}.dist-info"
    files[f"{info}/METADATA"] = f"Metadata-Version: 2.1\nName: {dist}\nVersion: {version}\nRequires-Python: >=3.9\n".encode()
    files[f"{info}/WHEEL"] = b"Wheel-Version: 1.0\nGenerator: build_wheels.py\nRoot-Is-Purelib: true\nTag: py3-none-any\n"
    record = []
    for name, data in files.items():
        digest = base64.urlsafe_b64encode(hashlib.sha256(data).digest()).rstrip(b"=").decode()
        record.append(f"{name},sha256={digest},{len(data)}")
    record.append(f"{info}/RECORD,,")
    files[f"{info}/RECORD"] = ("\n".join(record) + "\n").encode()
    path = os.path.join(out, f"{module}-{version}-py3-none-any.whl")
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in files.items():
            z.writestr(zipfile.ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0)), data)


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "wheels"
    os.makedirs(os.path.join(out, "changelogs"), exist_ok=True)
    for (dist, module, version), source in PACKAGES.items():
        build(out, dist, module, version, source)
    for dist, text in CHANGELOGS.items():
        with open(os.path.join(out, "changelogs", f"{dist}.md"), "w") as f:
            f.write(text)


if __name__ == "__main__":
    main()
