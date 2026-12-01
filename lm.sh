#!/usr/bin/env bash
# Run line mapping as a terminal command: ./lm.sh <v1> <v2> <out_dir>
# Works from any folder; paths are relative to where you run it.
here="$(cd "$(dirname "$0")" && pwd)"
exec uv run --project "$here" python "$here/lm.py" "$@"
