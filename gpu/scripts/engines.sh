#!/bin/bash
# Two vLLM engines on one GPU.   engines.sh start | stop | restart | status
# A = port 8101, B = port 8102. They start one after the other, because vLLM measures the free memory while it starts.
export PS=${PS:-/content/ps}
export PATH=$PS/venv/bin:$PATH   # like `source .venv/bin/activate`; vLLM looks for `ninja` there
export HF_HOME=$PS/hf HF_HUB_OFFLINE=1 VLLM_NO_USAGE_STATS=1 DO_NOT_TRACK=1
export VLLM_SERVER_DEV_MODE=1   # /sleep, /wake_up, /is_sleeping, /reset_prefix_cache
cd "$PS/run" || exit 1

start_one() {  # name port
  if curl -sf -o /dev/null "http://127.0.0.1:$2/health"; then echo "engine $1 already runs"; return; fi
  # 64 requests at a time, so that a queue is easy to make; the last flag returns X-Request-Id as many gateways expect.
  nohup setsid "$PS/venv/bin/vllm" serve Qwen/Qwen3-0.6B --host 127.0.0.1 --port "$2" \
    --gpu-memory-utilization "${SHARE:-0.4}" --max-model-len 16384 --max-num-seqs 64 \
    --enable-sleep-mode --enable-prompt-tokens-details --enable-request-id-headers ${EXTRA:-} \
    > "$PS/logs/engine-$1.log" 2>&1 < /dev/null &
  echo $! > "$PS/run/engine-$1.pid"
  for _ in $(seq 300); do
    curl -sf -o /dev/null "http://127.0.0.1:$2/health" && { echo "engine $1 is up after ${SECONDS} s"; return; }
    kill -0 "$(cat "$PS/run/engine-$1.pid")" 2> /dev/null || break
    sleep 1
  done
  echo "engine $1 did not start"; tail -30 "$PS/logs/engine-$1.log"; exit 1
}

stop_one() {
  local pid; pid=$(cat "$PS/run/engine-$1.pid" 2> /dev/null) || return
  kill -TERM -- "-$pid" 2> /dev/null; for _ in $(seq 40); do kill -0 "$pid" 2> /dev/null || break; sleep 0.5; done
  kill -KILL -- "-$pid" 2> /dev/null; rm -f "$PS/run/engine-$1.pid"; echo "engine $1 stopped"
}

case $1 in
  start) start_one A 8101; start_one B 8102 ;;
  stop) stop_one A; stop_one B ;;
  restart) stop_one A; stop_one B; sleep 2; start_one A 8101; start_one B 8102 ;;
  status) for p in 8101 8102; do curl -s -o /dev/null -w "$p %{http_code}\n" "http://127.0.0.1:$p/health"; done; nvidia-smi --query-gpu=memory.used,utilization.gpu --format=csv,noheader ;;
esac
