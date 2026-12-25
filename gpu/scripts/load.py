"""2. Load: the project's own benchmarks/multi-round-qa against each router and each routing logic.

    load.py ROUNDS SECONDS main group

The benchmark script is the group's for both trees (it only differs by the lock of #1090), so that both get the same load.
The prefix caches are emptied before every run, the users are new in every run, and the trees take turns going first."""
import collections
import csv
import json
import re
import subprocess
import sys
import time

from lib import ENGINES, HERE, MODEL, OUT, PS, idle, metrics, reset_caches, router, say, summary, total

LOGICS = {"roundrobin": [], "session": ["--session-key", "x-user-id"], "prefixaware": [], "priority": []}
SHAPE = ["--num-users", "40", "--num-rounds", "10", "--qps", "8", "--shared-system-prompt", "1000", "--user-history-prompt", "1000", "--answer-len", "100"]
COUNTERS = ("vllm:prefix_cache_queries_total", "vllm:prefix_cache_hits_total", "vllm:generation_tokens_total")
rounds, seconds, trees = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3:]
where = PS / "trees/group/benchmarks/multi-round-qa"
rows = OUT / "2_load.jsonl"


def counters():
    return {n: {k: total(metrics(u), k) for k in COUNTERS} for n, u in ENGINES.items()}


def reasons():
    out = collections.Counter()
    for u in ENGINES.values():
        for k, v in metrics(u).items():
            if k[0] == "vllm:request_success_total":
                out[dict(k[1:])["finished_reason"]] += v
    return out


def one(tree, logic, number, user):
    idle()
    reset_caches()
    with router(tree, *LOGICS[logic], logic=logic, note=f"load{number}") as r:
        before, ends = counters(), reasons()
        name = f"load-{tree}-{logic}-{number}"
        table = PS / "logs" / f"{name}.csv"
        started = time.time()
        with open(PS / "logs" / f"{name}.log", "w") as log:
            done = subprocess.run([str(PS / "venv/bin/python"), "multi-round-qa.py", *SHAPE, "--model", MODEL, "--base-url", f"{r.base}/v1", "--time", str(seconds), "--init-user-id", str(user), "--output", str(table), "--log-interval", "1000"],
                                  cwd=where, stdout=log, stderr=subprocess.STDOUT)
        took = time.time() - started
        time.sleep(3)
        text = re.sub(r"\x1b\[[0-9;]*m", "", (PS / "logs" / f"{name}.log").read_text())
        finished = list(csv.DictReader(open(table)))
        ttft = [float(x["ttft"]) * 1000 for x in finished]
        after, m = counters(), metrics(r.base)
        delta = {n: {k: after[n][k] - before[n][k] for k in COUNTERS} for n in ENGINES}
        sessions = collections.defaultdict(set)
        for sid, url in re.findall(r"with session id (\S+) to (\S+) at", r.lines()):
            sessions[sid].add(url)
        statuses = collections.Counter()
        for k, v in m.items():
            if k[0] == "vllm:request_latency_seconds_count":
                statuses[dict(k[1:])["status"]] += v
        now = reasons()
        row = {
            "tree": tree, "logic": logic, "round": number, "exit_code": done.returncode, "seconds": round(took, 1),
            "finished": len(finished), "answers without a token": sum(float(x["generation_tokens"]) == 0 for x in finished),
            "failed_in_the_client": len(re.findall(r"exception calling callback|Traceback", text)),
            "still_running_at_the_end": int((re.findall(r"Requests on-the-fly: (\d+)", text) or [-1])[-1]),
            "ttft_ms": summary(ttft), "routed": r.routed(), "sessions_on_two_engines": sum(len(s) > 1 for k, s in sessions.items() if k != "None"), "sessions": len(sessions) - ("None" in sessions),
            "prefix_hit_rate": round(sum(d["vllm:prefix_cache_hits_total"] for d in delta.values()) / max(1, sum(d["vllm:prefix_cache_queries_total"] for d in delta.values())), 4),
            "engine_finish_reasons": {k: now[k] - ends[k] for k in now if now[k] != ends[k]},
            "router_statuses": dict(statuses), "router_errors_total": total(m, "vllm:request_errors_total"), "errors_in_log": len(r.errors()), "first_errors": r.errors()[:3],
        }
    with open(rows, "a") as f:
        f.write(json.dumps(row) + "\n")
    say(json.dumps(row))


user = 1000
for number in range(1, rounds + 1):
    for logic in LOGICS:
        for tree in trees if number % 2 else trees[::-1]:
            one(tree, logic, number, user)
            user += 1000
say("LOAD DONE")
