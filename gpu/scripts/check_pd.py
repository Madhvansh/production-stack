"""6. Prefill and decode on two engines: engine A is `prefill`, engine B is `decode`.

    check_pd.py two-step main group        --routing-logic disaggregated_prefill, with the two normal engines
    check_pd.py orchestrated main group    --routing-logic disaggregated_prefill_orchestrated, with NixlConnector (engines_kv.sh nixl)"""
import json
import sys
import time

from lib import ENGINES, MODEL, events, idle, metrics, post, reset_caches, router, save, say, total

LABELS = ["--static-model-labels", "prefill,decode", "--prefill-model-labels", "prefill", "--decode-model-labels", "decode"]
LONG = " ".join(f"Item {i} is on shelf {i * 7 % 31}." for i in range(150)) + " On which shelf is item 3? Answer with the number only."
CHAT = {"model": MODEL, "messages": [{"role": "user", "content": LONG}], "max_tokens": 40, "temperature": 0, "seed": 1, "chat_template_kwargs": {"enable_thinking": False}}
CASES = {
    "chat": ("/v1/chat/completions", CHAT),
    "chat, streaming": ("/v1/chat/completions", {**CHAT, "stream": True}),
    "completion": ("/v1/completions", {"model": MODEL, "prompt": LONG, "max_tokens": 40, "temperature": 0, "seed": 1}),
    "chat with min_tokens 20": ("/v1/chat/completions", {**CHAT, "min_tokens": 20}),
    "refused by the decoder only (min_tokens above max_tokens)": ("/v1/chat/completions", {**CHAT, "min_tokens": 50}),
    "refused by the decoder only, streaming": ("/v1/chat/completions", {**CHAT, "min_tokens": 50, "stream": True}),
    "refused by both (temperature -1)": ("/v1/chat/completions", {**CHAT, "temperature": -1}),
    "/v1/responses": ("/v1/responses", {"model": MODEL, "input": LONG, "max_output_tokens": 60, "temperature": 0}),
}
COUNT = ("vllm:prompt_tokens_total", "vllm:generation_tokens_total", "vllm:external_prefix_cache_hits_total", "vllm:external_prefix_cache_queries_total")


def text(answer):
    if answer["status"] != 200:
        return None
    if answer["body"].startswith("data:") or answer["body"].startswith("event:"):
        return "".join((c.get("delta") or {}).get("content") or "" for p in events(answer["body"])[0] for c in p.get("choices", []))
    body = json.loads(answer["body"])
    if "choices" in body:
        return body["choices"][0].get("text") or (body["choices"][0].get("message") or {}).get("content")
    if "output" in body:
        return "".join(c.get("text", "") for o in body["output"] for c in (o.get("content") or []))
    return None


def counters():
    return {n: {k: total(metrics(u), k) or 0 for k in COUNT} for n, u in ENGINES.items()}


def run(base):
    out = {}
    for name, (path, body) in CASES.items():
        idle()
        reset_caches()  # otherwise engine B has the prompt in its own cache and needs nothing from engine A
        before = counters()
        a = post(base, path, body, timeout=90)
        time.sleep(1)
        after = counters()
        out[name] = {"status": a["status"], "content_type": next((v for k, v in a["headers"] if k.lower() == "content-type"), None), "text": text(a), "body": a["body"][:600], "error": a.get("error"), "seconds": round(a["seconds"], 2),
                     "tokens": {n: {k.split(":")[1]: after[n][k] - before[n][k] for k in COUNT} for n in ENGINES}}
    return out


if __name__ == "__main__":
    mode, trees = sys.argv[1], sys.argv[2:]
    results = {"engine B directly": run(ENGINES["B"])}
    for tree in trees:
        with router(tree, *LABELS, logic={"two-step": "disaggregated_prefill", "orchestrated": "disaggregated_prefill_orchestrated"}[mode]) as r:
            results[tree] = run(r.base)
            results[tree]["errors_in_log"] = r.errors()[:30]
    for name, found in results.items():
        for case in CASES:
            x = found[case]
            say(name, "|", case, "|", x["status"], x["content_type"], "| text as directly:", x["text"] == results["engine B directly"][case]["text"], "| generated A/B:", x["tokens"]["A"]["generation_tokens_total"], x["tokens"]["B"]["generation_tokens_total"],
                "| tokens of the prompt at B:", x["tokens"]["B"]["prompt_tokens_total"], "of them from the other engine:", x["tokens"]["B"]["external_prefix_cache_hits_total"], "|", x["body"][:160].replace("\n", " ") if x["status"] != 200 or not x["text"] else "")
    save(f"6_{mode}", results)
