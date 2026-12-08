#!/usr/bin/env bash
set -eu
src="$(dirname "$0")/files"
if [ -d "$src" ]; then cp -R "$src/." .; fi
