#!/usr/bin/env bash
# PreToolUse(Bash) guard. Runs even under bypassPermissions, where allow/deny
# rules are not reliably consulted. Exit 2 = block, stderr goes back to Claude.
set -uo pipefail

cmd=$(jq -r '.tool_input.command // empty')
[ -z "$cmd" ] && exit 0

# Strip quoted strings so a literal "rm" inside an echo/grep arg can't trip this.
probe=$(printf '%s' "$cmd" | sed "s/'[^']*'//g; s/\"[^\"]*\"//g")

# Match the blocked binary at the head of the command or after any shell
# separator (; && || | & newline) or inside $( ) / ` ` substitution, with or
# without a leading path. This catches `foo && rm -rf x`, not just `rm -rf x`.
if printf '%s' "$probe" | grep -qE '(^|[;&|`]|\$\(|\&\&|\|\||[[:space:]]&[[:space:]]|^[[:space:]]*)[[:space:]]*(/[^[:space:]]*/)?(git|rm|make)([[:space:]]|$)'; then
  blocked=$(printf '%s' "$probe" | grep -oE '(^|[;&|`(])[[:space:]]*(/[^[:space:]]*/)?(git|rm|make)([[:space:]]|$)' | grep -oE '(git|rm|make)' | sort -u | tr '\n' ' ')
  echo "BLOCKED by .claude/hooks/block-dangerous-commands.sh: this project forbids Claude from running [ ${blocked}] via Bash." >&2
  echo "Run it yourself in a terminal. Do not attempt to work around this with aliases, env vars, xargs, sh -c, or a different tool." >&2
  exit 2
fi

exit 0
