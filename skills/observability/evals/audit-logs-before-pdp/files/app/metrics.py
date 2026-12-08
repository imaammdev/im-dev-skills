"""A tiny stand-in for prometheus_client, with the same labels()/observe() shape."""


class Histogram:
    def __init__(self, name, labelnames=()):
        self.name, self.labelnames, self.series = name, tuple(labelnames), {}

    def labels(self, **labels):
        key = tuple(sorted(labels.items()))
        return self.series.setdefault(key, _Series())


class _Series:
    def __init__(self):
        self.values = []

    def observe(self, value):
        self.values.append(value)


CHECKOUT_SECONDS = Histogram("checkout_seconds", ["user_id"])
