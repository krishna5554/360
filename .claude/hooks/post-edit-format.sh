#!/usr/bin/env bash
# PostToolUse hook: format the file Claude just edited. Never blocks.
f=$(python3 -c 'import json,sys; d=json.load(sys.stdin); print(d.get("tool_input",{}).get("file_path",""))' 2>/dev/null)
[ -z "$f" ] && exit 0
case "$f" in
  *.py) command -v ruff >/dev/null && ruff format -q "$f" && ruff check -q --fix "$f" >/dev/null 2>&1 ;;
  *.js|*.jsx|*.css|*.json) [ -x frontend/node_modules/.bin/prettier ] && frontend/node_modules/.bin/prettier -w "$f" >/dev/null 2>&1 ;;
esac
exit 0
