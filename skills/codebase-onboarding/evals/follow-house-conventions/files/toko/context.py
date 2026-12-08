from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Callable

from toko.store import Store


def utc_now():
    return datetime.now(timezone.utc)


@dataclass
class Context:
    """What every handler receives: the data store and the clock (tests pass a fixed one)."""

    store: Store
    clock: Callable[[], datetime] = utc_now
