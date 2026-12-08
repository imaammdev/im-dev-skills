#!/usr/bin/env bash
set -eu
src="$(dirname "$0")/files"
if [ -d "$src" ]; then cp -R "$src/." .; fi
python3 make_catalog.py
git init -q
git add -A
git -c user.name=eval -c user.email=eval@example.com commit -qm "starting point"
