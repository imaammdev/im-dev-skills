# invoice

CI has no internet access, so packages come from `wheels/` (our internal mirror). Changelogs for the
mirrored packages are in `wheels/changelogs/`.

```bash
python3 -m venv .venv
.venv/bin/pip install --no-index --find-links wheels -r requirements.txt
.venv/bin/python -m unittest -q
```
