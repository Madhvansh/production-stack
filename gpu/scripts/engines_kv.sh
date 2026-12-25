#!/bin/bash
# Two engines that can hand KV cache to each other or report it, for the optional checks.   engines_kv.sh nixl | lmcache | stop
# nixl: vLLM's NixlConnector, for prefill and decode on two engines.
# lmcache: LMCacheConnectorV1 with the controller in the router, for KV-aware routing. The controller tells engines apart
#          by IP address only, so each engine gets its own loopback address.
export PS=${PS:-/content/ps}
export PATH=$PS/venv/bin:$PATH   # like `source .venv/bin/activate`; vLLM looks for `ninja` there
export HF_HOME=$PS/hf HF_HUB_OFFLINE=1 VLLM_NO_USAGE_STATS=1 DO_NOT_TRACK=1 PYTHONHASHSEED=123 VLLM_SERVER_DEV_MODE=1   # 123 as in the chart, for router and engines
here=$(cd "$(dirname "$0")" && pwd)
cd "$PS/run" || exit 1

start_one() {  # name host port kv-transfer-config
  nohup setsid "$PS/venv/bin/vllm" serve Qwen/Qwen3-0.6B --host "$2" --port "$3" \
    --gpu-memory-utilization "${SHARE:-0.4}" --max-model-len 16384 --max-num-seqs 64 --enable-prompt-tokens-details \
    --kv-transfer-config "$4" > "$PS/logs/engine-$1-$KIND.log" 2>&1 < /dev/null &
  echo $! > "$PS/run/engine-$1.pid"
  for _ in $(seq 300); do
    curl -sf -o /dev/null "http://$2:$3/health" && { echo "engine $1 is up after ${SECONDS} s"; return; }
    kill -0 "$(cat "$PS/run/engine-$1.pid")" 2> /dev/null || break
    sleep 1
  done
  echo "engine $1 did not start"; tail -40 "$PS/logs/engine-$1-$KIND.log"; exit 1
}

KIND=$1
case $1 in
  nixl)
    export VLLM_NIXL_SIDE_CHANNEL_HOST=127.0.0.1
    VLLM_NIXL_SIDE_CHANNEL_PORT=5601 start_one A 127.0.0.1 8101 '{"kv_connector":"NixlConnector","kv_role":"kv_both"}'
    VLLM_NIXL_SIDE_CHANNEL_PORT=5701 start_one B 127.0.0.1 8102 '{"kv_connector":"NixlConnector","kv_role":"kv_both"}' ;;
  lmcache)
    # The same variables as the chart writes for `lmcacheConfig` (tutorial 17), with loopback addresses.
    export LMCACHE_USE_EXPERIMENTAL=True LMCACHE_LOG_LEVEL=INFO LMCACHE_LOCAL_CPU=True LMCACHE_MAX_LOCAL_CPU_SIZE=5
    export LMCACHE_ENABLE_CONTROLLER=True LMCACHE_CONTROLLER_PULL_URL=127.0.0.1:19000 LMCACHE_CONTROLLER_REPLY_URL=127.0.0.1:19001 LMCACHE_LMCACHE_WORKER_HEARTBEAT_TIME=5
    export PYTHONPATH=$here/engine_ip   # see the file there
    ENGINE_IP=127.0.0.2 LMCACHE_LMCACHE_INSTANCE_ID=engine-a LMCACHE_LMCACHE_WORKER_PORTS=8501 LMCACHE_P2P_HOST=127.0.0.2 LMCACHE_P2P_INIT_PORTS=30081 start_one A 127.0.0.2 8101 '{"kv_connector":"LMCacheConnectorV1","kv_role":"kv_both"}'
    ENGINE_IP=127.0.0.3 LMCACHE_LMCACHE_INSTANCE_ID=engine-b LMCACHE_LMCACHE_WORKER_PORTS=8502 LMCACHE_P2P_HOST=127.0.0.3 LMCACHE_P2P_INIT_PORTS=30082 start_one B 127.0.0.3 8102 '{"kv_connector":"LMCacheConnectorV1","kv_role":"kv_both"}' ;;
  stop) "$here/engines.sh" stop ;;
esac
