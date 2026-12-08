import itertools

_ids = itertools.count(1)


class GatewayError(Exception):
    pass


def charge(card_token, amount_idr):
    if card_token.startswith("tok_declined"):
        raise GatewayError(f"card declined for token {card_token}")
    return {"id": f"ch_{next(_ids):06d}", "amount_idr": amount_idr}
