"""3c. vllm:avg_decoding_length of the router (#1206): the time from the first token to the end, in seconds.

    check_decoding.py main group p1206

Eight streamed answers of 200 tokens, one after another; the client measures the same time itself."""
import http.client
import json
import statistics
import sys
import time

from lib import ENGINES, MODEL, idle, metrics, router, save, say, total

BODY = {"model": MODEL, "messages": [{"role": "user", "content": "Tell me a long story."}], "max_tokens": 200, "ignore_eos": True, "temperature": 0, "stream": True}


def decoding_time(base):
    client = http.client.HTTPConnection("127.0.0.1", int(base.rsplit(":", 1)[1]), timeout=60)
    client.request("POST", "/v1/chat/completions", body=json.dumps(BODY), headers={"Content-Type": "application/json"})
    answer = client.getresponse()
    first = None
    while line := answer.readline():
        if line.startswith(b"data:") and first is None:
            first = time.perf_counter()
    client.close()
    return time.perf_counter() - first


results = {}
for tree in sys.argv[1:]:
    idle()
    with router(tree, note="decoding") as r:
        mine = [decoding_time(r.base) for _ in range(8)]
        time.sleep(1)
        page = metrics(r.base)
        results[tree] = {"client, average s": round(statistics.mean(mine), 3), "client, each": [round(x, 3) for x in mine], "router, vllm:avg_decoding_length per engine": {n: total(page, "vllm:avg_decoding_length", server=u) for n, u in ENGINES.items()}}
        say(tree, json.dumps(results[tree]))
save("3c_decoding", results)
