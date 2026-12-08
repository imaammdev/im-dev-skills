import os


def db_path():
    try:
        return os.environ["KASIR_DB"]
    except KeyError:
        raise RuntimeError("KASIR_DB is not set (see .env.example)") from None
