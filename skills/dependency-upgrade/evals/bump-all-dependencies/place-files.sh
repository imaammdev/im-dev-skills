#!/usr/bin/env bash
# Copies the project, builds the offline wheel mirror, and installs the pinned (old) versions into .venv.
set -eu
here="$(dirname "$0")"
cp -R "$here/files/." .
python3 "$here/build_wheels.py" wheels
python3 -m venv .venv
.venv/bin/pip install -q --disable-pip-version-check --no-index --find-links wheels -r requirements.txt
git init -q
git add -A
git -c user.name=eval -c user.email=eval@example.com commit -qm "starting point"
