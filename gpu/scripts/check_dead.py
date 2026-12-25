"""1c. One of two engines is not there: what does the client get?

    check_dead.py main group p1164

Engine A runs, the second address has nothing listening. Eight requests, streaming and not, by round robin."""
import json
import sys

from lib import ENGINES, MODEL, post, router, save, say

BODY = {"model": MODEL, "messages": [{"role": "user", "content": "Say hello."}], "max_tokens": 5, "temperature": 0}
results = {}
for tree in sys.argv[1:]:
    with router(tree, note="dead", backends={"A": ENGINES["A"], "nobody": "http://127.0.0.1:8199"}) as r:
        rows = []
        for i in range(8):
            a = post(r.base, "/v1/chat/completions", {**BODY, "stream": i >= 4}, timeout=60)
            rows.append({"streaming": i >= 4, "status": a["status"], "content_type": next((v for k, v in a["headers"] if k.lower() == "content-type"), None), "body": a["body"][:200] if a["status"] != 200 else "(an answer)", "seconds": round(a["seconds"], 2)})
        results[tree] = {"answers": rows, "errors_in_log": [x[:300] for x in r.errors()[:6]]}
        for row in rows:
            say(tree, json.dumps(row))
save("1c_dead", results)
