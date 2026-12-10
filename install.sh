#!/usr/bin/env bash
# Installs the Pi setup (cost router) into ~/.pi/agent. Does not overwrite existing files:
# if settings.json or models.json already exist, it leaves them alone and tells you to merge by hand.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
AGENT_DIR="${PI_CODING_AGENT_DIR:-$HOME/.pi/agent}"
RAW="https://raw.githubusercontent.com/earendil-works/pi/main/packages/coding-agent/examples/extensions/subagent"

mkdir -p "$AGENT_DIR/extensions/subagent" "$AGENT_DIR/agents" "$AGENT_DIR/prompts"

# 1. Cost router (virtual model router/auto)
cp "$HERE/extensions/cost-router.ts" "$AGENT_DIR/extensions/cost-router.ts"

# 2. Subagent extension from the Pi repo (official example; Pi has no built-in subagents)
for f in index.ts agents.ts; do
  curl -fsSL "$RAW/$f" -o "$AGENT_DIR/extensions/subagent/$f"
done

# 3. Agents and prompts
cp "$HERE"/agents/*.md "$AGENT_DIR/agents/"
cp "$HERE"/prompts/*.md "$AGENT_DIR/prompts/"

# 4. settings.json / models.json only if they don't exist
for f in settings.json models.json; do
  if [ -e "$AGENT_DIR/$f" ]; then
    echo "WARNING: $AGENT_DIR/$f already exists; left untouched. Merge it by hand with $HERE/$f"
  else
    cp "$HERE/$f" "$AGENT_DIR/$f"
  fi
done

echo "Done. Next: export OPENROUTER_API_KEY=...  (don't save it in files), then run: pi"
