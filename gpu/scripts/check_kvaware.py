"""6. KV-aware routing with LMCache: does a prompt go back to the engine that holds its KV cache?

    check_kvaware.py main group

The LMCache controller runs inside the router, so the router starts first and the engines register with it (engines_kv.sh lmcache).
Twelve long prompts from twelve users, then the same prompts from other users: only the KV cache says where they were."""
import json
import os
import re
import subprocess
import sys
import time

os.environ["PYTHONHASHSEED"] = "123"  # as in the chart, for router and engines: both hash the tokens

from lib import HERE, MODEL, OUT, PS, get, metrics, post, router, save, say, total

HOSTS = {"A": "http://127.0.0.2:8101", "B": "http://127.0.0.3:8102"}
ARGS = ["--lmcache-controller-port", "19000", "--lmcache-controller-reply-port", "19001", "--lmcache-controller-heartbeat-port", "19002", "--session-key", "x-user-id", "--kv-aware-threshold", "300"]


def prompt(i):
    return " ".join(f"Story {i}, part {k}: number {i * 31 + k * 7} opens door {k * i % 17}." for k in range(110))


def where(lines, request_id):
    m = re.search(rf"Routing request {request_id} with session id .*? to (\S+) at", lines)
    return next((n for n, u in HOSTS.items() if m and m[1] == u), None)


results = {}
for tree in sys.argv[1:]:
    with router(tree, *ARGS, logic="kvaware", backends=HOSTS) as r:
        started = subprocess.run(["bash", str(HERE / "engines_kv.sh"), "lmcache"], capture_output=True, text=True)
        say(tree, started.stdout.strip().replace("\n", " | ")[-600:])
        out = results[tree] = {"engines": started.stdout[-3000:]}
        try:
            if started.returncode:
                continue
            time.sleep(12)
            first, second, codes = {}, {}, []
            for i in range(12):
                codes.append(post(r.base, "/v1/completions", {"model": MODEL, "prompt": prompt(i), "max_tokens": 5, "temperature": 0}, headers={"X-Request-Id": f"first-{i}", "x-user-id": f"early-{i}"})["status"])
            time.sleep(4)
            for i in range(12):
                codes.append(post(r.base, "/v1/completions", {"model": MODEL, "prompt": prompt(i) + " And then?", "max_tokens": 5, "temperature": 0}, headers={"X-Request-Id": f"second-{i}", "x-user-id": f"late-{i}"})["status"])
            time.sleep(1)
            lines = r.lines()
            out["registered with the controller"] = re.findall(r"Registered instance-worker (.*?) \(", lines)
            first = {i: where(lines, f"first-{i}") for i in range(12)}
            second = {i: where(lines, f"second-{i}") for i in range(12)}
            out |= {"status": codes, "first": first, "second": second, "back on the same engine": sum(first[i] == second[i] for i in first), "found by kvaware": len(re.findall("found by kvaware router", lines)),
                    "prefix_cache_hits": {n: total(metrics(u), "vllm:prefix_cache_hits_total") for n, u in HOSTS.items()}, "errors_in_log": r.errors()[:20]}
            say(tree, json.dumps({k: v for k, v in out.items() if k != "engines"}))
        finally:
            subprocess.run(["bash", str(HERE / "engines_kv.sh"), "stop"])
            for n in HOSTS:  # the next tree starts its own engines and would overwrite these
                (PS / "logs" / f"engine-{n}-lmcache.log").rename(PS / "logs" / f"engine-{n}-lmcache-{tree}.log")
save("6_kvaware", results)
