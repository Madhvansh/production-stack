"""3b. Does a scrape of the router's /metrics hold up other requests (#1243)?

    check_scrape.py main group p1243

a) /version while a scrape is under way, 40 times, and 40 times without one.
b) Three streamed answers of 1500 tokens; one scrape per second. The longest pause between two pieces of the stream
   within 0.3 s after the start of a scrape, compared with moments without a scrape."""
import http.client
import json
import sys
import threading
import time

from lib import ENGINES, MODEL, get, idle, router, save, say, summary

BODY = {"model": MODEL, "messages": [{"role": "user", "content": "Tell me a long story."}], "max_tokens": 1500, "ignore_eos": True, "temperature": 0, "stream": True}


def small_requests(base):
    alone, during, scrapes = [], [], []
    get(base, "/metrics")
    for _ in range(40):
        alone.append(get(base, "/version")["seconds"] * 1000)
        time.sleep(0.02)
    for _ in range(40):
        scrape = threading.Thread(target=lambda: scrapes.append(get(base, "/metrics")["seconds"] * 1000))
        scrape.start()
        time.sleep(0.01)
        during.append(get(base, "/version")["seconds"] * 1000)
        scrape.join()
        time.sleep(0.05)
    return {"/version alone, ms": summary(alone), "/version during a scrape, ms": summary(during), "the scrape itself, ms": summary(scrapes)}


def stream(base):
    """Arrival times of the pieces of one streamed answer, while another thread scrapes once a second."""
    idle()
    client = http.client.HTTPConnection("127.0.0.1", int(base.rsplit(":", 1)[1]), timeout=60)
    client.request("POST", "/v1/chat/completions", body=json.dumps(BODY), headers={"Content-Type": "application/json"})
    answer = client.getresponse()
    times, scrapes, stop = [], [], threading.Event()

    def scraper():
        while not stop.wait(1.0):
            scrapes.append(time.perf_counter())
            get(base, "/metrics")

    thread = threading.Thread(target=scraper)
    thread.start()
    while line := answer.readline():
        if line.startswith(b"data:"):
            times.append(time.perf_counter())
    stop.set()
    thread.join()
    gaps = [(a, (b - a) * 1000) for a, b in zip(times, times[1:])]

    def longest(moment):
        near = [g for t, g in gaps if moment - g / 1000 <= t <= moment + 0.3]
        return max(near) if near else None

    inside = [t for t in scrapes if times[0] < t < times[-1] - 0.4]
    return [x for x in map(longest, inside) if x], [x for x in (longest(t + 0.5) for t in inside) if x]


results = {}


def run(name, base):
    results[name] = small_requests(base) if name != "engine A directly" else {}
    at, between = [], []
    for _ in range(3):
        a, b = stream(base)
        at += a
        between += b
    results[name]["longest pause in a stream at a scrape, ms"] = summary(at)
    results[name]["longest pause in a stream half a second later, ms"] = summary(between)
    say(name, json.dumps(results[name]))


run("engine A directly", ENGINES["A"])
for tree in sys.argv[1:]:
    with router(tree) as r:
        run(tree, r.base)
        results[tree]["errors_in_log"] = r.errors()[:20]
save("3b_scrape", results)
