"""3a. The router's /metrics next to the engines' own.

    check_metrics.py main group

Prefix cache: 24 requests with the same long beginning, then a wait of more than two of the router's own scrapes.
Queue: 300 requests at once; the engines take 64 each at a time, so about 86 wait at each. Both pages are read together, six times."""
import concurrent.futures
import json
import sys
import time

from lib import ENGINES, MODEL, STATS_INTERVAL, get, idle, metrics, post, reset_caches, router, save, say, total

BEGIN = "You are the assistant of a library. " + " ".join(f"Rule {i}: be brief, name the shelf, and never guess the title of a book." for i in range(90))
PREFIX = ("vllm:prefix_cache_queries_total", "vllm:prefix_cache_hits_total")
MINE = ("vllm:gpu_prefix_cache_queries_total", "vllm:gpu_prefix_cache_hits_total", "vllm:gpu_prefix_cache_hit_rate", "vllm:num_requests_running", "vllm:num_requests_waiting", "vllm:kv_cache_usage_perc",
        "vllm:num_prefill_requests", "vllm:num_decoding_requests", "vllm:avg_decoding_length", "vllm:avg_latency", "vllm:num_requests_swapped", "vllm:healthy_pods_total")
THEIRS = (*PREFIX, "vllm:num_requests_running", "vllm:num_requests_waiting", "vllm:kv_cache_usage_perc")


def side_by_side(base):
    own = metrics(base)
    out = {}
    for name, url in ENGINES.items():
        theirs = metrics(url)
        out[name] = {"router": {k: total(own, k, server=url) for k in MINE}, "engine": {k: total(theirs, k) for k in THEIRS}}
    return out


def ask(base, i, tokens, prefix=""):
    return post(base, "/v1/chat/completions", {"model": MODEL, "messages": [{"role": "system", "content": prefix or f"Number {i}."}, {"role": "user", "content": f"Question {i}: tell me about the sea."}],
                                               "max_tokens": tokens, "ignore_eos": True, "temperature": 0}, timeout=300)


results = {}
for tree in sys.argv[1:]:
    idle()
    reset_caches()
    with router(tree) as r:
        page = {}
        before = {n: {k: total(metrics(u), k) for k in PREFIX} for n, u in ENGINES.items()}
        codes = [ask(r.base, i, 8, BEGIN)["status"] for i in range(24)]
        time.sleep(2 * STATS_INTERVAL + 2)
        page["prefix cache"] = {"answers": {str(c): codes.count(c) for c in set(codes)}, "engines_before": before, "after": side_by_side(r.base)}
        for name, x in page["prefix cache"]["after"].items():
            say(tree, "engine", name, "| engine:", {k: x["engine"][k] for k in PREFIX}, "| router:", {k: v for k, v in x["router"].items() if "prefix" in k})

        with concurrent.futures.ThreadPoolExecutor(300) as pool:
            jobs = [pool.submit(ask, r.base, i, 600) for i in range(300)]
            rows = []
            time.sleep(STATS_INTERVAL + 1)
            for _ in range(6):
                rows.append({"seconds": round(time.time(), 1), **side_by_side(r.base)})
                time.sleep(1.5)
            codes = [j.result()["status"] for j in jobs]
        page["queue"] = {"answers": {str(c): codes.count(c) for c in set(codes)}, "readings": rows}
        for row in rows:
            for name in ENGINES:
                x = row[name]
                say(tree, "engine", name, "| engine running", x["engine"]["vllm:num_requests_running"], "waiting", x["engine"]["vllm:num_requests_waiting"], "kv", round(x["engine"]["vllm:kv_cache_usage_perc"] or 0, 3),
                    "| router running", x["router"]["vllm:num_requests_running"], "waiting", x["router"]["vllm:num_requests_waiting"], "kv", x["router"]["vllm:kv_cache_usage_perc"])
        time.sleep(STATS_INTERVAL + 2)
        page["afterwards"] = side_by_side(r.base)
        say(tree, "afterwards", json.dumps(page["afterwards"]["A"]["router"]))
        page["metrics_page"] = get(r.base, "/metrics")["body"]
        page["errors_in_log"] = r.errors()[:20]
        results[tree] = page
save("3a_metrics", results)
