"""Split a restaurant bill between friends (patungan)."""


def split(total, people, service_pct=0, tax_pct=0):
    """Return how much each person pays, in whole Rupiah.

    service_pct and tax_pct are percentages (e.g. 5 and 11). Tax is charged on the
    total after service, as most restaurants in Indonesia do.
    """
    if people <= 0:
        raise ValueError("people must be at least 1")
    with_service = total * (1 + service_pct / 100)
    with_tax = with_service * (1 + tax_pct / 100)
    share = round(with_tax / people)
    return [share] * people
