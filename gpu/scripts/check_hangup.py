"""1b. A client hangs up. Does the engine stop generating?

    check_hangup.py REPEATS main group p1040

Each request asks for TOKENS tokens (ignore_eos). A streaming client leaves after 20 chunks, the other one after a second,
that is before the first byte. After that the engine's own counters say how many more tokens it produced."""
import http.client
import json
import sys
import time

from check_hangup_cases import CASES, TOKENS
from lib import ENGINES, idle, metrics, router, save, say, summary, total

def tokens():
    return sum(total(metrics(u), "vllm:generation_tokens_total") for u in ENGINES.values())


def finished():
    out = {}
    for u in ENGINES.values():
        for k, v in metrics(u).items():
            if k[0] == "vllm:request_success_total":
                reason = dict(k[1:])["finished_reason"]
                out[reason] = out.get(reason, 0) + v
    return out


def one(base, path, body):
    port = int(base.rsplit(":", 1)[1])
    before, ends = tokens(), finished()
    client = http.client.HTTPConnection("127.0.0.1", port, timeout=60)
    client.request("POST", path, body=json.dumps(body), headers={"Content-Type": "application/json"})
    if body.get("stream"):
        answer = client.getresponse()
        seen = 0
        while seen < 20:
            seen += answer.readline().startswith(b"data:")
        answer.close()
    else:
        time.sleep(1.0)
    client.close()
    left = time.perf_counter()
    at_leave = tokens() - before
    last, changed = at_leave, 0.0
    while time.perf_counter() - left < 60:
        now = tokens() - before
        if now != last:
            last, changed = now, time.perf_counter() - left
        elif time.perf_counter() - left - changed > 1.5:
            break
        time.sleep(0.03)
    after = finished()
    return {"tokens_when_the_client_left": at_leave, "tokens_in_the_end": last, "tokens_after": last - at_leave, "seconds_until_the_engine_stopped": round(changed, 2),
            "finished": {k: after[k] - ends.get(k, 0) for k in after if after[k] != ends.get(k, 0)}}


repeats, trees = int(sys.argv[1]), sys.argv[2:]
results = {"tokens_asked_for": TOKENS}


def run(name, base):
    results[name] = {}
    for case, (path, body) in CASES.items():
        idle()
        runs = [one(base, path, body) for _ in range(repeats)]
        ends = {}
        for r in runs:
            for k, v in r["finished"].items():
                ends[k] = ends.get(k, 0) + v
        results[name][case] = {"runs": runs, "tokens_after": summary([r["tokens_after"] for r in runs], 0), "seconds": summary([r["seconds_until_the_engine_stopped"] for r in runs], 2), "finished": ends}
        say(name, "|", case, "| tokens after:", results[name][case]["tokens_after"], "| s:", results[name][case]["seconds"], "|", ends)


run("engine A directly", ENGINES["A"])
for tree in trees:
    with router(tree) as r:
        run(tree, r.base)
        m = metrics(r.base)
        results[tree]["router: vllm:request_latency_seconds_count by status"] = {dict(k[1:])["status"]: total(m, "vllm:request_latency_seconds_count", status=dict(k[1:])["status"]) for k in m if k[0] == "vllm:request_latency_seconds_count"}
        results[tree]["router: vllm:num_requests_running in the end"] = total(m, "vllm:num_requests_running")
        results[tree]["errors_in_log"] = r.errors()[:20]
        say(tree, results[tree]["router: vllm:request_latency_seconds_count by status"], "still running for the router:", results[tree]["router: vllm:num_requests_running in the end"], "log errors:", len(r.errors()))
save("1b_hangup", results)
