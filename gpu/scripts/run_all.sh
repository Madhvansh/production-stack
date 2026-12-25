#!/bin/bash
# All checks one after another, each with its own log in $PS/logs.   run_all.sh [name of the first step] [name of the last step]
# setup.sh has to be done and the engines have to run (engines.sh start). Nothing else may use the GPU meanwhile.
export PS=${PS:-/content/ps} PYTHONUNBUFFERED=1
cd "$(dirname "$0")" || exit 1
py="$PS/venv/bin/python"
first=$1 last=$2 on=$([ -z "$1" ] && echo yes)
step() {  # name command...
  local name=$1; shift
  [ "$name" = "$first" ] && on=yes
  [ "$on" = yes ] || return
  for port in 8101 8102; do curl -sf -m 20 -o /dev/null "http://127.0.0.1:$port/health" || { echo "[$(date -u +%H:%M:%S)] an engine is down before $name, restarting"; ./engines.sh restart; break; }; done
  echo "[$(date -u +%H:%M:%S)] START $name: $*"
  "$@" > "$PS/logs/$name.log" 2>&1; echo "[$(date -u +%H:%M:%S)] END $name, exit $?"
  [ "$name" = "$last" ] && { echo "[$(date -u +%H:%M:%S)] STOPPED after $name"; exit; }
}
step 1a_basic      $py check_basic.py main group p1169
step 1b_hangup     $py check_hangup.py 5 main group p1040 p1234
step 1b_hangup_gpu $py check_hangup_gpu.py 3 main group p1040
step 2_load        $py load.py 3 60 main group
step 3a_metrics    $py check_metrics.py main group p1146 p1170 p1206
step 3b_scrape     $py check_scrape.py main group p1243
step 3c_decoding   $py check_decoding.py main group p1206
step 4_sleep       $py check_sleep.py main group p1189 p1197 p1106x1197
step 5_reset       $py check_reset.py main group p1106
step 1c_dead       $py check_dead.py main group p1164
step 6_two-step    $py check_pd.py two-step main group p1261
step 6_tokenize    $py check_tokenize.py main group p1101
echo "[$(date -u +%H:%M:%S)] ALL DONE"
