def error(status, code, message):
    """The one error shape every endpoint returns: (status, {"error": {"code", "message"}})."""
    return status, {"error": {"code": code, "message": message}}
