#!/usr/bin/env bash
# Stop hook: run the backend tests quietly and surface failures to Claude.
out=$(bash scripts/test.sh -q 2>&1) || { echo "$out" | tail -30 >&2; exit 2; }
exit 0
