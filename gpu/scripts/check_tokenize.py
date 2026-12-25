"""6. KV-aware routing asks an engine to count tokens (/tokenize) if the router can't load the tokenizer itself (#1101).

    check_tokenize.py main group p1101

Here the router gets an empty model cache, so it has to ask engine A. Three times engine A answers normally, three times its
API process is frozen (SIGSTOP), as if it hung. Meanwhile another client asks the router for /version. No LMCache is needed for this."""
import json
import os
import signal
import sys
import tempfile
import threading
import time

from lib import MODEL, PS, get, post, router, save, say

ARGS = ["--lmcache-controller-port", "19000", "--lmcache-controller-reply-port", "19001", "--lmcache-controller-heartbeat-port", "19002", "--session-key", "x-user-id"]
BODY = {"model": MODEL, "prompt": "The capital of France is", "max_tokens": 5, "temperature": 0}


def one(base, frozen):
    pid = int((PS / "run/engine-A.pid").read_text())
    answer = {}
    if frozen:
        os.kill(pid, signal.SIGSTOP)
    try:
        # The session id sends the request itself to engine B or A by the hash ring; only the counting always goes to A.
        thread = threading.Thread(target=lambda: answer.update(post(base, "/v1/completions", BODY, headers={"x-user-id": "someone"}, timeout=60)))
        thread.start()
        time.sleep(0.5)
        waits = []
        until = time.time() + (13 if frozen else 1)
        while time.time() < until:
            waits.append(get(base, "/version", timeout=60)["seconds"])
            time.sleep(0.1)
    finally:
        if frozen:
            os.kill(pid, signal.SIGCONT)
    thread.join()
    return {"longest wait for /version, s": round(max(waits), 2), "requests to /version": len(waits), "the completion itself": answer["status"], "after, s": round(answer["seconds"], 1)}


results = {}
for tree in sys.argv[1:]:
    with tempfile.TemporaryDirectory() as empty:
        os.environ["ROUTER_HF_HOME"] = empty  # lib.py hands this to the router as its model cache, instead of $PS/hf
        with router(tree, *ARGS, logic="kvaware", note="tokenize") as r:
            results[tree] = {"engine A answers": [one(r.base, False) for _ in range(3)], "engine A is frozen": [one(r.base, True) for _ in range(3)], "errors_in_log": [x[:300] for x in r.errors()[:10]]}
        del os.environ["ROUTER_HF_HOME"]
    for k, v in results[tree].items():
        say(tree, "|", k, "|", json.dumps(v)[:900])
save("6_tokenize", results)
