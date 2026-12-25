#!/bin/bash
# The two checks that need engines with a KV connector. They stop the normal engines first.   run_kv.sh pd | kvaware
export PS=${PS:-/content/ps} PYTHONUNBUFFERED=1
cd "$(dirname "$0")" || exit 1
py="$PS/venv/bin/python"
./engines.sh stop
case $1 in
  pd)
    uv pip install --python "$py" nixl || exit 1   # adds only nixl, nixl-cu12 and nixl-cu13
    ./engines_kv.sh nixl || exit 1
    $py check_pd.py orchestrated main group p1126
    $py check_pd_responses.py main group p1126 ;;
  kvaware) $py check_kvaware.py main group ;;   # starts and stops the engines itself, after the router
esac
echo "exit $?"
./engines_kv.sh stop
