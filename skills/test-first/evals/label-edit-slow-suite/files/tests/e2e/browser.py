"""Stands in for a real browser in this repository: each page load takes as long as one would."""
import re
import time

import forms

PAGE_LOAD_SECONDS = 12


class Browser:
    def __init__(self):
        self.path = None
        self.html = ""
        self.values = {}

    def visit(self, path):
        time.sleep(PAGE_LOAD_SECONDS)
        self.path, self.html, self.values = path, forms.render(path), {}
        return self

    def fill(self, label, value):
        """Type into the field the visible label names, the way a user finds it."""
        found = re.search(r'<label for="([^"]+)">%s</label>' % re.escape(label), self.html)
        if not found:
            raise AssertionError('no field labelled "%s" on %s' % (label, self.path))
        name = re.search(r'<input id="%s" name="([^"]+)"' % re.escape(found.group(1)), self.html).group(1)
        self.values[name] = value
        return self

    def submit(self):
        time.sleep(PAGE_LOAD_SECONDS)
        self.html = forms.submit(self.path, self.values)
        return self

    def text(self):
        return re.sub(r"<[^>]+>", " ", self.html)
