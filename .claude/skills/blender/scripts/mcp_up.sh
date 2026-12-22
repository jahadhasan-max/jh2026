#!/usr/bin/env bash
# Start headless Blender with the MCP add-on listening on localhost, then use mcp_call.py.
#   mcp_up.sh            (idempotent; log: ~/.cache/blender-agent/mcp_host.log)
set -euo pipefail
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
H="${BLENDER_AGENT_HOME:-$HOME/.cache/blender-agent}"
VER="${BLENDER_MCP_VERSION:-2.7.0}"          # pinned: read the code again before bumping
PY="$("$DIR/bootstrap.sh")"
ENV="$H/mcp-$VER"
[ -x "$ENV/bin/mcp-for-blender" ] || { uv venv -q --allow-existing -p 3.13 "$ENV"; uv pip install -q -p "$ENV/bin/python" "mcp-for-blender==$VER"; }
PORT="${BLENDER_PORT:-9876}"
up() { (exec 3<>"/dev/tcp/127.0.0.1/$PORT") 2>/dev/null; }
if ! up; then
  ADDON="$(ls "$ENV"/lib/python*/site-packages/blender_mcp/bundled/addon.py)"
  DISABLE_TELEMETRY=true BLENDERMCP_NO_UPDATE_CHECK=1 PYTHONPATH="$DIR/../lib" \
    nohup setsid "$PY" "$DIR/mcp_host.py" "$ADDON" "$PORT" >"$H/mcp_host.log" 2>&1 </dev/null &
  for _ in $(seq 60); do up && break; sleep 0.5; done
fi
up && echo "blender MCP host up on localhost:$PORT" || { tail -20 "$H/mcp_host.log"; exit 1; }
