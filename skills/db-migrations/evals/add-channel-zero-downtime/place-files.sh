#!/usr/bin/env bash
set -eu
src="$(dirname "$0")/files"
if [ -d "$src" ]; then cp -R "$src/." .; fi
git init -q
git add -A
git -c user.name=eval -c user.email=eval@example.com commit -qm "starting point"
