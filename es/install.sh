#!/usr/bin/env bash
# Instala el setup de Pi (router de costos) en ~/.pi/agent. No pisa archivos que ya existan:
# si settings.json o models.json ya existen, los deja y te avisa para que los mezcles a mano.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
AGENT_DIR="${PI_CODING_AGENT_DIR:-$HOME/.pi/agent}"
RAW="https://raw.githubusercontent.com/earendil-works/pi/main/packages/coding-agent/examples/extensions/subagent"

mkdir -p "$AGENT_DIR/extensions/subagent" "$AGENT_DIR/agents" "$AGENT_DIR/prompts"

# 1. Router de costos (modelo virtual router/auto)
cp "$HERE/extensions/cost-router.ts" "$AGENT_DIR/extensions/cost-router.ts"

# 2. Extensión de subagentes del repo de Pi (ejemplo oficial; Pi no trae subagentes de serie)
for f in index.ts agents.ts; do
  curl -fsSL "$RAW/$f" -o "$AGENT_DIR/extensions/subagent/$f"
done

# 3. Agentes y prompts
cp "$HERE"/agents/*.md "$AGENT_DIR/agents/"
cp "$HERE"/prompts/*.md "$AGENT_DIR/prompts/"

# 4. settings.json / models.json solo si no existen
for f in settings.json models.json; do
  if [ -e "$AGENT_DIR/$f" ]; then
    echo "AVISO: $AGENT_DIR/$f ya existe; no lo toqué. Mezcla a mano con $HERE/$f"
  else
    cp "$HERE/$f" "$AGENT_DIR/$f"
  fi
done

echo "Listo. Falta: export OPENROUTER_API_KEY=...  (no la guardes en archivos) y luego: pi"
