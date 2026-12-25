"""5. /reset_prefix_cache of #1106, with the engine's real answer.

    check_reset.py main group p1106

For each engine: fill the cache, reset it through the router, and see how many tokens of the same prompt come from the cache afterwards.
Then a reset while a request is still running, which vLLM may refuse, once directly and once through the router."""
import json
import sys
import threading
import time

from lib import ENGINES, MODEL, get, idle, post, router, save, say

LONG = " ".join(f"Item {i} is on shelf {i * 7 % 31}." for i in range(200))


def cached(url):
    answer = json.loads(post(url, "/v1/completions", {"model": MODEL, "prompt": LONG, "max_tokens": 1, "temperature": 0})["body"])
    return {"prompt": answer["usage"]["prompt_tokens"], "from the cache": (answer["usage"].get("prompt_tokens_details") or {}).get("cached_tokens")}


def short(answer):
    return {k: answer[k] for k in ("status", "body", "error") if k in answer}


def while_running(url, reset):
    """Resets while a long answer is being generated on that engine."""
    thread = threading.Thread(target=post, args=(url, "/v1/completions", {"model": MODEL, "prompt": LONG, "max_tokens": 1500, "ignore_eos": True, "temperature": 0}))
    thread.start()
    time.sleep(1.5)
    answer = short(reset())
    thread.join()
    return answer


results = {"engine directly": {}}
for name, url in ENGINES.items():
    idle()
    cached(url)
    results["engine directly"][name] = {"second time": cached(url), "reset": short(post(url, "/reset_prefix_cache")), "after the reset": cached(url), "reset during a request": while_running(url, lambda: post(url, "/reset_prefix_cache"))}
say("engine directly", json.dumps(results["engine directly"], indent=1))
for tree in sys.argv[1:]:
    results[tree] = {}
    with router(tree) as r:
        ids = r.engine_ids()
        for name, url in ENGINES.items():
            idle()
            cached(url)
            path = f"/reset_prefix_cache?id={ids[name]}"
            results[tree][name] = {"second time": cached(url), "reset": short(post(r.base, path)), "after the reset": cached(url), "reset during a request": while_running(url, lambda: post(r.base, path))}
        results[tree]["without an id"] = short(post(r.base, "/reset_prefix_cache"))
        results[tree]["unknown id"] = short(post(r.base, "/reset_prefix_cache?id=nobody"))
        results[tree]["errors_in_log"] = r.errors()[:20]
    say(tree, json.dumps(results[tree], indent=1))
save("5_reset", results)
