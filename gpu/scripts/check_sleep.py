"""4. Sleep mode through the router: /sleep, /is_sleeping, /wake_up with two tags, a request while one engine sleeps, answers afterwards.

    check_sleep.py main group p1189 p1197

Both engines run with --enable-sleep-mode and VLLM_SERVER_DEV_MODE=1. Level 1 moves the weights to the CPU and drops the KV cache.
What the engine did is always read from the engine itself."""
import json
import sys
import threading
import time

from lib import ENGINES, MODEL, get, idle, post, router, save, say

ASK = {"model": MODEL, "messages": [{"role": "user", "content": "Name three large rivers in Europe. Answer in one sentence."}], "max_tokens": 60, "temperature": 0, "seed": 1, "chat_template_kwargs": {"enable_thinking": False}}


def short(answer):
    return {k: answer[k] for k in ("status", "body", "error") if k in answer} | {"seconds": round(answer["seconds"], 2)}


def text(answer):
    return json.loads(answer["body"])["choices"][0]["message"]["content"] if answer["status"] == 200 else short(answer)


def asleep(url):
    return json.loads(get(url, "/is_sleeping", timeout=20)["body"]).get("is_sleeping")


def lines_with(name, word, start):
    """What the engine's own access log says about calls to one path."""
    from lib import PS
    log = (PS / "logs" / f"engine-{name}.log").read_text(errors="replace")[start:]
    return [x[x.find('"'):].strip() for x in log.split("\n") if word in x and "HTTP/1.1" in x]


def size(name):
    from lib import PS
    return len((PS / "logs" / f"engine-{name}.log").read_text(errors="replace"))


results = {}
right = {n: text(post(u, "/v1/chat/completions", ASK)) for n, u in ENGINES.items()}
results["answers before any sleep"] = right
say(right)
A = ENGINES["A"]
for tree in sys.argv[1:]:
    idle()
    out = results[tree] = {}
    with router(tree) as r:
        ids = r.engine_ids()
        me = f"id={ids['A']}"

        # Sleep, and what the router says about it.
        mark = size("A")
        out["POST /sleep?level=1"] = short(post(r.base, f"/sleep?{me}&level=1"))
        time.sleep(1)
        out["engine says is_sleeping after it"] = asleep(A)
        out["GET /is_sleeping"] = short(get(r.base, f"/is_sleeping?{me}"))
        out["access log of the engine, /sleep"] = lines_with("A", "/sleep", mark)

        # Six requests while engine A sleeps; nobody waits longer than 12 seconds.
        got = [None] * 6

        def ask(i):
            got[i] = post(r.base, "/v1/chat/completions", ASK, timeout=12)

        threads = [threading.Thread(target=ask, args=(i,)) for i in range(6)]
        for t in threads:
            t.start()
            time.sleep(0.2)
        for t in threads:
            t.join()
        out["six requests while A sleeps"] = {"routed": r.routed(), "answers": [{"status": g["status"], "seconds": round(g["seconds"], 1), "error": g.get("error"), "right": g["status"] == 200 and text(g) in right.values()} for g in got]}
        out["engine A healthy after them"] = get(A, "/health", timeout=20)["status"]

        # Wake up with two tags, in both orders.
        for order in (("weights", "kv_cache"), ("kv_cache", "weights")):
            if not asleep(A):
                post(A, "/sleep?level=1")
                time.sleep(1)
            mark = size("A")
            name = f"POST /wake_up?tags={order[0]}&tags={order[1]}"
            out[name] = {"before, engine says is_sleeping": asleep(A), "answer": short(post(r.base, f"/wake_up?{me}&tags={order[0]}&tags={order[1]}")), "access log of the engine": lines_with("A", "/wake_up", mark)}
            time.sleep(1)
            out[name]["after, engine says is_sleeping"] = asleep(A)
            if asleep(A):  # wake the rest directly, so that the next step starts from the same state
                direct = post(A, f"/wake_up?tags={order[0]}")
                time.sleep(1)
                out[name]["woken directly with the first tag"] = {"status": direct["status"], "engine says is_sleeping": asleep(A)}
            out[name]["answer afterwards is right"] = text(post(A, "/v1/chat/completions", ASK, timeout=60)) == right["A"]

        # And once more through the router, now that both are awake.
        again = [post(r.base, "/v1/chat/completions", ASK, timeout=60) for _ in range(4)]
        out["four answers through the router afterwards"] = [g["status"] == 200 and text(g) in right.values() for g in again]
        out["errors_in_log"] = r.errors()[:20]
    say(tree, json.dumps(out, indent=1))
save("4_sleep", results)
