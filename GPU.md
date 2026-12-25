# The open pull requests with real vLLM engines on a GPU

24 December 2026. Two real vLLM engines on one GPU, and in front of them the router: once from `main` (405a2fa7), once from the group. The group is `main` with the 71 pull requests from [RESULTS.md](RESULTS.md) that go together, [1223](https://github.com/vllm-project/production-stack/pull/1223) and [line.patch](triage/patches/line.patch). 1223 has had that line itself since the evening of that day.

Claude, an AI assistant, wrote the scripts and this page and ran the checks. The numbers come from the runs. The raw results are in [gpu/results](gpu/results), the scripts in [gpu/scripts](gpu/scripts).

## In short

- **Nothing that was tested here works worse in the group than on `main`.** Under load, 11,177 requests with four kinds of routing, none failed on either side, and the times are the same within the spread between runs.
- **Twelve pull requests of the group repair faults that show on `main` with real engines, and in the group they are gone.** The numbers are below.
- **The worst of them is in prefill/decode routing.** On `main`, `/v1/responses` on the orchestrated route answered 200 with garbled text, six times out of six. [1126](https://github.com/vllm-project/production-stack/pull/1126) repairs it.
- **Two pairs belong together:** [1040](https://github.com/vllm-project/production-stack/pull/1040) with [1234](https://github.com/vllm-project/production-stack/pull/1234), and [1189](https://github.com/vllm-project/production-stack/pull/1189) with [1197](https://github.com/vllm-project/production-stack/pull/1197). Each one alone repairs only half.
- **[1243](https://github.com/vllm-project/production-stack/pull/1243) is not in the group, so there the router still stops for 100 ms at every scrape of `/metrics`, as on `main`.** With 1243 the pause is gone.

## What ran

| | |
|---|---|
| Machine | Google Colab, NVIDIA L4 with 23,034 MiB, driver 580.82.07, 12 processors, 52 GB of memory, Ubuntu 24.04.5 |
| Versions | Python 3.12.3, vllm 0.32.0, torch 2.13.0, lmcache 0.5.6, fastapi 0.136.3, aiohttp 3.14.5, all from `uv sync --all-extras --all-groups` in the group's tree. The full list is in [packages.txt](gpu/results/packages.txt). For the prefill/decode checks nixl 1.6.0 was added |
| Engines | Two `vllm serve Qwen/Qwen3-0.6B`, each with `--gpu-memory-utilization 0.4 --max-model-len 16384 --max-num-seqs 64 --enable-sleep-mode --enable-prompt-tokens-details --enable-request-id-headers` and `VLLM_SERVER_DEV_MODE=1` |
| Router | Static service discovery, `--engine-stats-interval 5`, otherwise the defaults |

All routers ran one after another in front of the same two engines and from the same Python environment. No `vllm_router` package is installed in it, so the source folder alone decides what runs. Every folder is checked against the hash of its git tree and carries its own version name, and the running router has to give that name at `/version` before a check begins.

Where the group behaves differently, `main` with only that one pull request (and 1223 and the line) ran as well. In every case it showed the same change, so the pull request named in the last column is the cause.

## The checks

| What was done | `main` | The group | Pull request |
|---|---|---|---|
| **Normal use** | | | |
| Chat and completion, streamed and not, two each, compared with the engine's own answers | Same text, token counts and content type, but `Date` and `X-Request-Id` come twice | The same answers, each header once | [1169](https://github.com/vllm-project/production-stack/pull/1169) |
| Five kinds of requests that the engine refuses, two each | Status 400 and the engine's text arrive unchanged | The same | – |
| A client leaves during a streamed answer, 5 times | The engine stops at once, but the router counts a `success` | The engine stops at once, counted as `aborted` | [1234](https://github.com/vllm-project/production-stack/pull/1234) |
| A client leaves after one second, before the first byte of an answer that isn't streamed, 10 times | The engine goes on to the end: 1,827 to 1,830 more tokens, 11.6 seconds. The GPU is at 100 % two, three and four seconds later. Counted as `success` | No further token, the GPU is at 0 % after two seconds. Counted as `aborted` | [1040](https://github.com/vllm-project/production-stack/pull/1040), [1234](https://github.com/vllm-project/production-stack/pull/1234) |
| Nothing listens at one of the two engine addresses, 8 requests | 4 answers, and 4 times status 500 with the plain text `Internal Server Error` | 4 answers, and 4 times status 503 with JSON | [1164](https://github.com/vllm-project/production-stack/pull/1164) |
| **Load** | Table below | Table below | – |
| **Metrics** | | | |
| The router's prefix cache counters, after 24 requests with the same beginning | 0 queries and 0 hits. Engine A itself had 14,344,274 and 11,336,288 | Exactly the engines' numbers | [1146](https://github.com/vllm-project/production-stack/pull/1146) |
| 300 requests at once, `/metrics` read six times next to the engines' own | 64 run and 86 wait at each engine. The router shows 150 as running and has no number for waiting requests or KV cache use | The router shows the 86 waiting requests and the KV cache use as of its last look at the engines. Still 150 as running | [1170](https://github.com/vllm-project/production-stack/pull/1170) |
| `vllm:avg_decoding_length` after eight streamed answers | −1 | 1.146 and 1.150 s. The client measured 1.148 s | [1206](https://github.com/vllm-project/production-stack/pull/1206) |
| Another request during a scrape of `/metrics`, 40 times | Takes 93 ms instead of 0.7 ms (median) | The same, 93 ms | [1243](https://github.com/vllm-project/production-stack/pull/1243), not in the group. With it 0.8 ms |
| The longest pause in a streamed answer at a scrape, 24 times | 106 ms instead of 7 ms (median) | The same, 108 ms | [1243](https://github.com/vllm-project/production-stack/pull/1243), not in the group. With it 7 ms |
| **Sleep mode** | | | |
| `/sleep` and `/wake_up` through the router | The engine obeys, but the client gets a 500 | 200 | [1197](https://github.com/vllm-project/production-stack/pull/1197) |
| `/wake_up` with the tags `weights` and `kv_cache`, in both orders | Only the last tag reaches the engine, and it stays half asleep | Both arrive, and the engine is awake | [1189](https://github.com/vllm-project/production-stack/pull/1189) |
| Six requests while engine A sleeps | The three that go to engine A wait until the client gives up after 12 s | The same | – (see below) |
| Four answers after waking up | Right (the missing tag was sent to the engine directly) | Right | – |
| **Cache reset** | | | |
| `/reset_prefix_cache` through the router | 404, there is no such route | The same | [1106](https://github.com/vllm-project/production-stack/pull/1106), not in the group, see below |
| **Prefill and decode on two engines** | | | |
| Two-step route, the decoder refuses the request | Status 200, with the error in the body. Streamed answers come as `application/json` | Status 400. Streamed answers come as `text/event-stream` | [1261](https://github.com/vllm-project/production-stack/pull/1261) |
| Orchestrated route with NIXL: chat and completion, streamed and not | The right text, and all of the prompt (1,667 tokens) comes from the other engine | The same | – |
| The same route, a valid request with `min_tokens: 20` | 400: `min_tokens must be less than or equal to max_tokens=1, got 20` | 200 with the right text | [1126](https://github.com/vllm-project/production-stack/pull/1126) |
| The same route, `/v1/responses`, six prompts | 200 with garbled text, 6 of 6. The prefill engine writes a whole answer, too | 5 of 6 exactly as from the engine itself. The sixth goes on in other words after 199 characters, and so does `main`'s chat answer to this prompt | [1126](https://github.com/vllm-project/production-stack/pull/1126) |
| **KV-aware routing** | | | |
| The router can't load the tokenizer, and the engine it asks instead hangs, 3 times | Every other request to the router waits, too, for 9.5 s | The others go on, in less than 0.01 s | [1101](https://github.com/vllm-project/production-stack/pull/1101) |
| Twelve long prompts, then the same prompts from other users, with LMCache's controller in the router | 12 of 12 go back to the engine that has them in its KV cache | The same | – |

### Load

The project's `benchmarks/multi-round-qa`: 40 users with up to 10 rounds each, 8 requests per second, a system prompt of 1,000 tokens that all users share, 1,000 tokens of their own, answers of 100 tokens. Three runs of 60 seconds for each line, the trees took turns, and the prefix caches were emptied before every run. Both trees got the group's copy of the script, which differs from `main`'s only by the lock of [1090](https://github.com/vllm-project/production-stack/pull/1090).

| Routing | Tree | Requests | Failed | Median time to first token, ms (each run) | 95th percentile, ms (each run) | Prefix cache hits |
|---|---|---|---|---|---|---|
| `roundrobin` | `main` | 1,359 | 0 | 180, 184, 184 | 308, 302, 295 | 76 to 77 % |
| `roundrobin` | group | 1,359 | 0 | 186, 190, 184 | 316, 310, 311 | 76 to 77 % |
| `session` | `main` | 1,432 | 0 | 165, 166, 173 | 253, 242, 240 | 90 % |
| `session` | group | 1,417 | 0 | 169, 162, 166 | 242, 259, 270 | 90 % |
| `prefixaware` | `main` | 1,439 | 0 | 98, 101, 99 | 988, 1,000, 862 | 71 to 72 % |
| `prefixaware` | group | 1,445 | 0 | 99, 99, 99 | 993, 964, 820 | 71 to 73 % |
| `priority` | `main` | 1,366 | 0 | 182, 190, 181 | 304, 298, 317 | 76 to 78 % |
| `priority` | group | 1,360 | 0 | 184, 184, 179 | 316, 303, 305 | 76 to 78 % |

No difference between the trees is clearly larger than the spread between the runs of one tree. With `session`, no user ever changed the engine.

## Worth knowing about single pull requests

- **[1040](https://github.com/vllm-project/production-stack/pull/1040) and [1234](https://github.com/vllm-project/production-stack/pull/1234):** with 1040 alone the engine stops, but the request still counts as a `success`. With 1234 alone only the 5 streamed answers count as `aborted`; the 10 others stay a `success`, because the router doesn't notice that the client has left.
- **[1189](https://github.com/vllm-project/production-stack/pull/1189) and [1197](https://github.com/vllm-project/production-stack/pull/1197):** with 1197 alone the router answers `{"status":"success"}` to a `/wake_up` with two tags, although the engine is still half asleep.
- **[1106](https://github.com/vllm-project/production-stack/pull/1106)** passes on the engine's real answer. After `{"success":true}`, 0 of 2,225 prompt tokens came from the cache, and 2,224 before. While a request was running the answer was `{"success":false}`, as from the engine itself. It also changes two other routes: vLLM 0.32.0 answers `/sleep` and `/wake_up` with a body, so the router then says `{"status":"sleeping","level":1}` and no longer `{"status":"success"}`. A comment in the change says these answers are empty, and the documentation shows `success`.
- **[1126](https://github.com/vllm-project/production-stack/pull/1126)** repairs the orchestrated route only. On the two-step route the prefill engine still writes the whole answer to `/v1/responses` (60 tokens instead of 1), also in the group. The text is right there, because nothing is handed over.
- **[1261](https://github.com/vllm-project/production-stack/pull/1261)** passes on the status, but not the reason: the client reads `Decoder error: Bad Request`, and the engine had said `min_tokens must be less than or equal to max_tokens=40, got 50`.

## The same on both sides, and nothing in the group changes it

- With static service discovery the router doesn't know that an engine sleeps, and goes on sending it requests.
- If all users share a system prompt, `prefixaware` sends nearly everything to one engine: 98 to 99 % of the requests in every run. That is why its 95th percentile is about three times as high.
- An engine address where nothing listens still gets every second request.
- The first and the third point are with the router's defaults. `--static-backend-health-checks` sends every engine a small test request once a minute and leaves out those that fail. It was not switched on here.
- KV-aware routing recognises engines by their IP address only. In a first try both engines reported the machine's own address instead of those that the router had for them, and it found 0 of 12 prompts. In Kubernetes every pod has its own address.

## How to repeat it

On Ubuntu 24.04 with an NVIDIA GPU of 24 GB or more, git, curl, Python 3 and a CUDA compiler (`nvcc`, which vLLM uses once at its first start). `$PS` can be any empty folder. Start in the folder `gpu` of this branch.

```bash
export PS=/content/ps
mkdir -p $PS/logs && cp -r scripts $PS/ && cd $PS/scripts
bash setup.sh            # sources, environment, model: about 2 minutes
bash engines.sh start    # the two engines: about 4 minutes
bash run_all.sh          # all checks except the next two: about 75 minutes
bash run_kv.sh pd        # orchestrated prefill/decode with NIXL: about 9 minutes
bash run_kv.sh kvaware   # KV-aware routing with LMCache: about 8 minutes
python3 table_load.py $PS/results/2_load.jsonl
```

`trees.json` pins every commit and the hash of every merged tree. Each check is a script of its own and says at its top what it does: `check_basic.py`, `check_hangup.py`, `check_hangup_gpu.py`, `check_dead.py`, `load.py`, `check_metrics.py`, `check_scrape.py`, `check_decoding.py`, `check_sleep.py`, `check_reset.py`, `check_pd.py`, `check_pd_responses.py`, `check_tokenize.py`, `check_kvaware.py`. `run_all.sh` and `run_kv.sh` show the exact arguments.

## What was not tested

- Kubernetes, the Helm chart and the operator. The engines were plain processes with static service discovery, so the sleep labels of the Kubernetes discovery are not covered.
- Large models, several GPUs, long runs. This was one small model, two engines, and 60 seconds for each load run.
- `loadaware` routing, KV-aware routing under load, LoRA, embeddings, audio, images, the semantic cache, tracing.
- Engines with an API key, and the router's health checks.
- The other 59 pull requests of the group on their own. They took part in every run of the group, but no check here looks at what each of them repairs.
