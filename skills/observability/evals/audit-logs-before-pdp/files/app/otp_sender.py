SENT = []


class SendError(Exception):
    pass


def send(phone, code):
    if not phone.startswith("+62"):
        raise SendError("only Indonesian numbers are supported")
    SENT.append((phone, code))
