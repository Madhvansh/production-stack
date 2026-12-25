"""1a. Normal use: every request goes to the engine itself and then through each router; the answers have to be the same.

    check_basic.py main group
"""
import collections
import json
import sys

from lib import ENGINES, MODEL, events, get, post, reset_caches, router, save, say

QUESTION = [{"role": "user", "content": "Name three large rivers in Europe. Answer in one sentence."}]
CHAT = {"model": MODEL, "messages": QUESTION, "max_tokens": 60, "temperature": 0, "seed": 1, "chat_template_kwargs": {"enable_thinking": False}}
PLAIN = {"model": MODEL, "prompt": "The capital of France is", "max_tokens": 40, "temperature": 0, "seed": 1}
USAGE = {"stream": True, "stream_options": {"include_usage": True}}

GOOD = {
    "chat": ("/v1/chat/completions", CHAT),
    "chat, streaming": ("/v1/chat/completions", {**CHAT, **USAGE}),
    "completion": ("/v1/completions", PLAIN),
    "completion, streaming": ("/v1/completions", {**PLAIN, **USAGE}),
}
REFUSED = {
    "temperature -1": ("/v1/chat/completions", {**CHAT, "temperature": -1}),
    "temperature -1, streaming": ("/v1/chat/completions", {**CHAT, "temperature": -1, "stream": True}),
    "max_tokens above the context": ("/v1/completions", {**PLAIN, "max_tokens": 1000000}),
    "prompt longer than the context": ("/v1/completions", {**PLAIN, "prompt": "hello " * 20000}),
    "messages missing": ("/v1/chat/completions", {k: v for k, v in CHAT.items() if k != "messages"}),
}


def read(kind, answer):
    """Text, usage and end of a chat or completion answer, streaming or not."""
    if answer["status"] != 200:
        return {"status": answer["status"], "body": answer["body"][:500]}
    if "streaming" in kind:
        parts, done = events(answer["body"])
        pick = (lambda c: (c.get("delta") or {}).get("content") or "") if "chat" in kind else (lambda c: c.get("text") or "")
        text = "".join(pick(c) for p in parts for c in p.get("choices", []))
        usage = next((p["usage"] for p in reversed(parts) if p.get("usage")), None)
        reason = next((c["finish_reason"] for p in reversed(parts) for c in p.get("choices", []) if c.get("finish_reason")), None)
        return {"status": 200, "text": text, "tokens": [usage["prompt_tokens"], usage["completion_tokens"]] if usage else None, "finish": reason, "done": done, "parts": len(parts)}
    body = json.loads(answer["body"])
    choice = body["choices"][0]
    return {"status": 200, "text": choice["message"]["content"] if "chat" in kind else choice["text"], "tokens": [body["usage"]["prompt_tokens"], body["usage"]["completion_tokens"]], "finish": choice["finish_reason"]}


def twice(answer):
    count = collections.Counter(k.lower() for k, _ in answer["headers"])
    return sorted(k for k, n in count.items() if n > 1)


def kind_of(answer):
    return next((v for k, v in answer["headers"] if k.lower() == "content-type"), None)


def all_of(base):
    """Everything twice, so that round robin reaches both engines."""
    out = {"good": {}, "refused": {}}
    for name, (path, body) in GOOD.items():
        answers = [post(base, path, body, headers={"X-Request-Id": f"check-{i}"}) for i in range(2)]
        out["good"][name] = {"answers": [read(name, a) for a in answers], "content_type": kind_of(answers[0]), "headers_sent_twice": twice(answers[0]),
                             "request_id": [v for k, v in answers[0]["headers"] if k.lower() == "x-request-id"]}
    for name, (path, body) in REFUSED.items():
        answers = [post(base, path, body) for _ in range(2)]
        out["refused"][name] = {"answers": [{"status": a["status"], "body": a["body"]} for a in answers], "content_type": kind_of(answers[0])}
    return out


results = {}
reset_caches()
direct = {name: all_of(url) for name, url in ENGINES.items()}
results["engine A"], results["engine B"] = direct["A"], direct["B"]
results["engine A"]["models"] = json.loads(get(ENGINES["A"], "/v1/models")["body"])
for tree in sys.argv[1:]:
    with router(tree) as r:
        found = all_of(r.base)
        found["models"] = json.loads(get(r.base, "/v1/models")["body"])
        found["routed"] = r.routed()
        found["unknown model"] = {k: v for k, v in post(r.base, "/v1/chat/completions", {**CHAT, "model": "no-such-model"}).items() if k in ("status", "body")}
        found["not json"] = {k: v for k, v in post(r.base, "/v1/chat/completions", raw="{not json").items() if k in ("status", "body")}
        found["errors_in_log"] = r.errors()
        results[tree] = found

same = {}
for tree in sys.argv[1:]:
    rows = {}
    for name in GOOD:
        a, b = results["engine A"]["good"][name]["answers"], results[tree]["good"][name]["answers"]
        keys = ("status", "text", "tokens", "finish", "done")
        rows[name] = {"same_as_engine": all({k: x.get(k) for k in keys} == {k: a[0].get(k) for k in keys} for x in b), "status": [x["status"] for x in b], "headers_sent_twice": results[tree]["good"][name]["headers_sent_twice"]}
    for name in REFUSED:
        a, b = results["engine A"]["refused"][name]["answers"], results[tree]["refused"][name]["answers"]
        rows[name] = {"status_engine": a[0]["status"], "status_router": [x["status"] for x in b], "same_body": all(x["body"] == a[0]["body"] for x in b)}
    same[tree] = rows
    say(tree, "routed", results[tree]["routed"], "log errors", len(results[tree]["errors_in_log"]))
    for name, row in rows.items():
        say("  ", name, row)
results["compared"] = same
save("1a_basic", results)
