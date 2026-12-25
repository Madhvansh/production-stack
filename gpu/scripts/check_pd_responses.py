"""6. /v1/responses with prefill and decode on two engines and real KV transfer (#1126): is the answer the right one?

    check_pd_responses.py main group p1126        with NixlConnector (engines_kv.sh nixl)

Six prompts of different lengths, temperature 0, 60 tokens. The caches are emptied before every request. The text is compared with
the one engine B gives when it is asked directly. The same prompts go to /v1/chat/completions as well, for comparison."""
import json
import sys

from check_pd import LABELS, text
from lib import ENGINES, MODEL, idle, post, reset_caches, router, save, say

PROMPTS = [" ".join(f"Item {i} is on shelf {i * 7 % 31}." for i in range(n)) + f" On which shelf is item {n // 3}? Answer with the number only." for n in (20, 45, 80, 120, 170, 230)]


def ask(base):
    out = {"/v1/responses": [], "/v1/chat/completions": []}
    for prompt in PROMPTS:
        for path, body in (("/v1/responses", {"input": prompt, "max_output_tokens": 60}), ("/v1/chat/completions", {"messages": [{"role": "user", "content": prompt}], "max_tokens": 60})):
            idle()
            reset_caches()
            a = post(base, path, {"model": MODEL, "temperature": 0, **body}, timeout=90)
            out[path].append({"status": a["status"], "text": text(a)})
    return out


if __name__ == "__main__":
    results = {"engine B directly": ask(ENGINES["B"]), "engine B directly, again": ask(ENGINES["B"])}
    for tree in sys.argv[1:]:
        with router(tree, *LABELS, logic="disaggregated_prefill_orchestrated", note="responses") as r:
            results[tree] = ask(r.base)
    for name, found in results.items():
        for path, answers in found.items():
            right = [a["text"] == b["text"] for a, b in zip(answers, results["engine B directly"][path])]
            say(name, "|", path, "| status", [a["status"] for a in answers], "| same text as directly:", sum(right), "of", len(right))
    say("examples from main:", json.dumps([a["text"][:150] for a in results["main"]["/v1/responses"]]))
    save("6_responses", results)
