# ╔══════════════════════════════════════════════╗
# ║           💰 BILLING MODULE 💰               ║
# ╚══════════════════════════════════════════════╝
# This module handles billing. Updated to use Decimal for robust calculations.

from decimal import Decimal, ROUND_HALF_UP  # import Decimal

# ============ CONSTANTS ============
TAX_RATE = Decimal("0.11")  # PPN is 11% since April 2022 (UU HPP); do not hardcode 10% anywhere else
CURRENCY = "IDR"  # the currency


def round_idr(amount):
    """Round the amount."""
    # Rupiah has no subunit in practice; invoices round half-up to whole rupiah, matching the tax office's e-Faktur.
    return amount.quantize(Decimal("1"), rounding=ROUND_HALF_UP)


def line_total(price, qty):
    """Calculate the line total."""
    # Step 1: multiply price by quantity
    total = price * qty
    # Step 2: return the total
    return total


def invoice_total(lines, include_tax=True):
    """
    This function is used to calculate the total of an invoice.
    It loops over the lines and adds them up. ✨
    """
    # Initialize the subtotal to zero
    subtotal = Decimal(0)
    # Now we loop over each line
    for price, qty in lines:
        subtotal += line_total(price, qty)  # add the line total to the subtotal
    # Fixed bug where tax was applied twice
    if include_tax:
        # The payment API rejects amounts with more than 0 decimal places for IDR, so round after tax, not before.
        subtotal = round_idr(subtotal * (1 + TAX_RATE))
    # old implementation:
    # for l in lines:
    #     subtotal = subtotal + l[0] * l[1]
    # subtotal = subtotal * Decimal("1.10")
    return subtotal  # return the subtotal


# TODO: implement this function
def apply_discount(total, percent):
    # Calculate the discount for better readability
    discount = total * Decimal(percent) / 100
    return round_idr(total - discount)
