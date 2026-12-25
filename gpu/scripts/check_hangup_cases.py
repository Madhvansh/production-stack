"""The requests of check_hangup.py and check_hangup_gpu.py."""
from lib import MODEL

TOKENS = 2000
BODY = {"model": MODEL, "max_tokens": TOKENS, "ignore_eos": True, "temperature": 0}
CASES = {
    "chat, streaming, left after 20 chunks": ("/v1/chat/completions", {**BODY, "stream": True, "messages": [{"role": "user", "content": "Tell me a long story."}]}),
    "chat, not streaming, left after 1 s": ("/v1/chat/completions", {**BODY, "messages": [{"role": "user", "content": "Tell me a long story."}]}),
    "completion, not streaming, left after 1 s": ("/v1/completions", {**BODY, "prompt": "Once upon a time"}),
}
