#!/usr/bin/env bash
# PreToolUse hook: stop commands that would wipe data or push to main.
cmd=$(python3 -c 'import json,sys; print(json.load(sys.stdin).get("tool_input",{}).get("command",""))' 2>/dev/null)
if echo "$cmd" | grep -Eq 'git push.*(origin )?main( |$)|rm -rf /|git push --force'; then
  echo "Blocked by .claude/hooks/guard-bash.sh: no pushes to main or force pushes; open a PR instead." >&2
  exit 2
fi
exit 0
