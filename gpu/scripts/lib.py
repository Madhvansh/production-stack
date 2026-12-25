"""Helpers for all checks: start a router from one source tree, talk HTTP, read metrics."""
import contextlib
import http.client
import json
import os
import pathlib
import re
import signal
import statistics
import subprocess
import time
import urllib.parse

PS = pathlib.Path(os.environ.get("PS", "/content/ps"))
HERE = pathlib.Path(__file__).resolve().parent
OUT = PS / "results"
OUT.mkdir(parents=True, exist_ok=True)
MODEL = "Qwen/Qwen3-0.6B"
ENGINES = {"A": "http://127.0.0.1:8101", "B": "http://127.0.0.1:8102"}
TREES = json.loads((HERE / "trees.json").read_text())["trees"]
STATS_INTERVAL = 5  # seconds between the router's own scrapes of the engines


def say(*parts):
    print(time.strftime("[%H:%M:%S]", time.gmtime()), *parts, flush=True)


def call(base, method, path, body=None, headers=None, timeout=180, raw=None):
    """One request on a fresh connection. Returns status, all headers (repeated ones too), body and seconds."""
    where = urllib.parse.urlsplit(base)
    connection = http.client.HTTPConnection(where.hostname, where.port, timeout=timeout)
    data = raw if raw is not None else (json.dumps(body) if body is not None else None)
    started = time.perf_counter()
    try:
        connection.request(method, path, body=data, headers={"Content-Type": "application/json", **(headers or {})})
        answer = connection.getresponse()
        text = answer.read().decode("utf-8", "replace")
        return {"status": answer.status, "headers": answer.getheaders(), "body": text, "seconds": time.perf_counter() - started}
    except Exception as error:
        return {"status": None, "error": f"{type(error).__name__}: {error}", "headers": [], "body": "", "seconds": time.perf_counter() - started}
    finally:
        connection.close()


def get(base, path, **more):
    return call(base, "GET", path, **more)


def post(base, path, body=None, **more):
    return call(base, "POST", path, body=body, **more)


def events(text):
    """The JSON objects of a server-sent event stream, and whether it ended with [DONE]."""
    lines = [x[5:].strip() for x in text.split("\n") if x.startswith("data:")]
    return [json.loads(x) for x in lines if x != "[DONE]"], bool(lines) and lines[-1] == "[DONE]"


def metrics(base):
    """All samples of a /metrics page as {(name, (label, value), ...): number}."""
    page = get(base, "/metrics")
    assert page["status"] == 200, page
    found = {}
    for line in page["body"].split("\n"):
        m = re.match(r"([a-zA-Z_:][\w:]*)(?:\{(.*)\})? (\S+)$", line)
        if m:
            labels = tuple(sorted(re.findall(r'(\w+)="((?:[^"\\]|\\.)*)"', m[2] or "")))
            found[(m[1], *labels)] = float(m[3])
    return found


def total(samples, name, **labels):
    """Sum over all samples of one name that carry the given labels. None if there is none."""
    hits = [v for k, v in samples.items() if k[0] == name and all((a, b) in k[1:] for a, b in labels.items())]
    return sum(hits) if hits else None


@contextlib.contextmanager
def router(tree, *extra, logic="roundrobin", note="", interval=STATS_INTERVAL, backends=None, port=None):
    """Runs the router of one source tree in front of both engines.

    No vllm_router is installed in the environment, so PYTHONPATH alone decides which source runs. Every tree has a
    _version.py with its own name, and the running router has to give that name at /version."""
    port = port or 8200 + list(TREES).index(tree)
    base = f"http://127.0.0.1:{port}"
    urls = list((backends or ENGINES).values())
    log = PS / "logs" / f"router-{tree}-{logic}{'-' + note if note else ''}.log"
    args = ["--port", str(port), "--service-discovery", "static", "--static-backends", ",".join(urls), "--static-models", ",".join([MODEL] * len(urls)),
            "--engine-stats-interval", str(interval), "--log-stats", "--routing-logic", logic, *extra]
    env = {**os.environ, "PYTHONPATH": str(PS / "trees" / tree / "src"), "PYTHONUNBUFFERED": "1", "PYTHONDONTWRITEBYTECODE": "1", "HF_HOME": os.environ.get("ROUTER_HF_HOME") or str(PS / "hf"), "HF_HUB_OFFLINE": "1"}
    with open(log, "a") as out:
        process = subprocess.Popen([str(PS / "venv/bin/python"), "-m", "vllm_router.app", *args], cwd=PS / "run", env=env, stdout=out, stderr=subprocess.STDOUT, start_new_session=True)
    try:
        for _ in range(240):
            if process.poll() is not None:
                raise RuntimeError(f"router {tree} ended: {log.read_text()[-2000:]}")
            if get(base, "/health", timeout=5)["status"] == 200:
                break
            time.sleep(0.5)
        version = json.loads(get(base, "/version")["body"])["version"]
        want = f"{tree}+{TREES[tree]['tree'][:12]}"
        assert version == want, (version, want)
        yield Router(base, tree, process, log, args)
    finally:
        with contextlib.suppress(ProcessLookupError):
            os.killpg(process.pid, signal.SIGTERM)
        try:
            process.wait(20)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGKILL)
            process.wait()


class Router:
    def __init__(self, base, tree, process, log, args):
        self.base, self.tree, self.process, self.log, self.args = base, tree, process, log, args
        self.start = log.stat().st_size

    def lines(self):
        """What this router has logged since it was ready."""
        with open(self.log, "rb") as f:
            f.seek(self.start)
            return re.sub(r"\x1b\[[0-9;]*m", "", f.read().decode("utf-8", "replace"))

    def routed(self):
        """How many requests went to each engine, from the router's own log."""
        text = self.lines()
        return {name: len(re.findall(rf"Routing request \S+ with session id .*? to {re.escape(url)} at", text)) for name, url in ENGINES.items()}

    def errors(self):
        return re.findall(r"^.*(?:ERROR|Traceback|Exception).*$", self.lines(), re.M)

    def engine_ids(self):
        """Engine name -> the id under which this router knows it. Static ids come in the order of --static-backends."""
        cards = json.loads(get(self.base, "/engines")["body"])
        return dict(zip(ENGINES, [c["engine_id"] for c in cards]))


def reset_caches():
    """Empties the prefix cache of both engines directly, so that every run starts the same way."""
    for url in ENGINES.values():
        answer = post(url, "/reset_prefix_cache")
        assert answer["status"] == 200, answer


def idle(seconds=60):
    """Waits until both engines have stopped generating."""
    last, since, deadline = None, time.time(), time.time() + seconds
    while time.time() < deadline:
        now = [total(metrics(u), "vllm:generation_tokens_total") for u in ENGINES.values()]
        if now != last:
            last, since = now, time.time()
        elif time.time() - since > 1.0:
            return True
        time.sleep(0.2)
    return False


def summary(values, digits=1):
    values = sorted(values)
    if not values:
        return None
    return {"n": len(values), "min": round(values[0], digits), "median": round(statistics.median(values), digits),
            "p95": round(values[min(len(values) - 1, int(0.95 * len(values)))], digits), "max": round(values[-1], digits)}


def save(name, data):
    path = OUT / f"{name}.json"
    path.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n")
    say("wrote", path)
