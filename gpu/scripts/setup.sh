#!/bin/bash
# Builds the merged source trees and one Python environment. Everything goes to $PS.   setup.sh
set -euo pipefail
export PS=${PS:-/content/ps}
HERE=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$PS/logs" "$PS/trees" "$PS/run"
cd "$PS"
say() { echo "[$(date -u +%H:%M:%S)] $*"; }

say "machine"
nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv
grep PRETTY_NAME /etc/os-release; uname -r; nproc; free -g | sed -n 2p; df -h /content | tail -1

# `git merge-tree --write-tree` needs git 2.38
if [ "$(printf '%s\n2.38\n' "$(git --version | awk '{print $3}')" | sort -V | head -1)" != 2.38 ]; then
  say "newer git"
  add-apt-repository -y ppa:git-core/ppa > "$PS/logs/git.log" 2>&1
  apt-get update -qq >> "$PS/logs/git.log" 2>&1
  apt-get install -y -qq git >> "$PS/logs/git.log" 2>&1
fi
git --version
command -v uv > /dev/null || pip install -q uv
uv --version

say "sources"
[ -d fork ] || git clone -q --branch triage https://github.com/Madhvansh/production-stack.git fork
[ -d stack ] || git clone -q --no-checkout https://github.com/vllm-project/production-stack.git stack
python3 "$HERE/trees.py"

say "environment: uv sync --all-extras --all-groups in the group's tree"
export UV_PROJECT_ENVIRONMENT=$PS/venv UV_PYTHON=3.12
( cd trees/group && time uv sync --quiet --all-extras --all-groups )
# Without the installed project, only PYTHONPATH decides which router runs.
uv pip uninstall --python "$PS/venv/bin/python" vllm-router
# The build above writes this file; every tree gets one that names the tree, and the router serves it at /version.
python3 "$HERE/trees.py" versions
uv pip freeze --python "$PS/venv/bin/python" > "$PS/logs/packages.txt"
"$PS/venv/bin/python" --version
grep -iE '^(vllm|torch|lmcache|transformers|fastapi|starlette|aiohttp|uvicorn|prometheus-client|openai|pandas)==' "$PS/logs/packages.txt"

say "model"
export HF_HOME=$PS/hf HF_HUB_DISABLE_TELEMETRY=1
"$PS/venv/bin/hf" download Qwen/Qwen3-0.6B > "$PS/logs/model.log" 2>&1 || { tail -5 "$PS/logs/model.log"; exit 1; }
tail -1 "$PS/logs/model.log"
say "SETUP DONE"
