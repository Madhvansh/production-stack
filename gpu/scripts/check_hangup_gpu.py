"""1b, second look. Is the GPU really idle after a client hung up?

    check_hangup_gpu.py REPEATS main group p1040

vLLM counts tokens in its API process, which forgets a request when it is aborted. So this asks the GPU instead:
its load (nvidia-smi) 2, 3 and 4 seconds after the client of a non-streaming request has left. Nothing else runs meanwhile."""
import http.client
import json
import subprocess
import sys
import time

from check_hangup_cases import CASES
from lib import idle, router, save, say


def load():
    return int(subprocess.run(["nvidia-smi", "--query-gpu=utilization.gpu", "--format=csv,noheader,nounits"], capture_output=True, text=True, check=True).stdout)


def quiet():
    """Waits until the GPU itself has been idle for two seconds."""
    idle()
    since = time.time()
    while time.time() - since < 2:
        if load() > 0:
            since = time.time()
        time.sleep(0.2)


repeats, trees = int(sys.argv[1]), sys.argv[2:]
results = {}
path, body = CASES["chat, not streaming, left after 1 s"]
for tree in trees:
    with router(tree, note="gpu") as r:
        rows = []
        for _ in range(repeats):
            quiet()
            client = http.client.HTTPConnection("127.0.0.1", int(r.base.rsplit(":", 1)[1]), timeout=60)
            client.request("POST", path, body=json.dumps(body), headers={"Content-Type": "application/json"})
            time.sleep(1.0)
            row = {"just before the client leaves": load()}
            client.close()
            left = time.time()
            for second in (2, 3, 4):
                time.sleep(max(0, left + second - time.time()))
                row[f"{second} s after"] = load()
            rows.append(row)
        results[tree] = rows
        say(tree, "GPU load in percent:", rows)
save("1b_hangup_gpu", results)
