# The open pull requests of production-stack, sorted

24 December 2026, all 213, compared with `main` at 405a2fa7.

| Group | Number |
|---|---|
| Looks ready, tested in [RESULTS.md](RESULTS.md) | 88 |
| [Needs a small change](#needs-a-small-change) | 21 |
| [There is another one for the same thing](#several-for-the-same-thing) | 13 |
| [Already on main](#already-on-main) | 24 |
| [Needs a maintainer's decision](#needs-a-maintainers-decision) | 38 |
| [Drafts and older ones](#drafts-and-older-ones) | 28 |
| Not looked at: [1097](https://github.com/vllm-project/production-stack/pull/1097) | 1 |

Claude, an AI assistant, sorted them by reading the changes. It can be wrong: if a pull request of yours is in the wrong place, please open an issue in this fork, and it gets corrected.

## Needs a small change

| Pull request | Title | What is missing |
|---|---|---|
| [937](https://github.com/vllm-project/production-stack/pull/937) | [Feat][Router] Support multiple API keys for multi-tenant authentication (#759) | Conflicts with `main`, and `values.schema.json` has to be generated again. An owner is waiting for both since July. |
| [945](https://github.com/vllm-project/production-stack/pull/945) | [Bugfix][Router] service_discovery: add has_ever_seen_model to K8sServiceNameServiceDiscovery | It remembers the `model` label, which the chart fills with the short name, but a request asks for the served name. A model such as `meta-llama/…` would still get a 404. Read, not run. |
| [983](https://github.com/vllm-project/production-stack/pull/983) | [Feat] Add timeouts to VLLM Router configuration | Only the generated `values.schema.json` is missing. An owner approved it on 29 July: [review](https://github.com/vllm-project/production-stack/pull/983#pullrequestreview-6492772110). |
| [986](https://github.com/vllm-project/production-stack/pull/986) | feat(helm/raySpec): allow customizing the Ray head node readiness probe (#742) | Conflicts with `main`. |
| [1002](https://github.com/vllm-project/production-stack/pull/1002) | [Feat] add tolerations to router deployment in helm chart | A space at the end of a line, and `values.schema.json` has to be generated. Draft [1006](https://github.com/vllm-project/production-stack/pull/1006) has a chart test for the same change: [review](https://github.com/vllm-project/production-stack/pull/1002#pullrequestreview-6492774186). |
| [1042](https://github.com/vllm-project/production-stack/pull/1042) | [Doc] Clarify prefix-aware and KV-cache-aware routing differences | One of its two commits isn't signed off. |
| [1045](https://github.com/vllm-project/production-stack/pull/1045) | [Router][Bugfix] KV-aware routing: tokenize chat-completions bodies through the chat template | Conflicts with `main`. |
| [1060](https://github.com/vllm-project/production-stack/pull/1060) | [CI/Build][Router] Enable lmcache 0.5.4 for the kvaware router stack | Conflicts with `main`, which already has LMCache 0.5.6. The image for KV-aware routing and tutorial 17 still name old versions. |
| [1061](https://github.com/vllm-project/production-stack/pull/1061) | [Router][Bugfix] Defensive fallbacks in kvaware routing: 503 on no endpoints, session/QPS on unmapped instance | Conflicts with `main`. Its first half is also in [1101](https://github.com/vllm-project/production-stack/pull/1101). |
| [1063](https://github.com/vllm-project/production-stack/pull/1063) | fix: Add OpenAPI request body schema to all POST routes for Swagger UI | Conflicts with `main`. |
| [1085](https://github.com/vllm-project/production-stack/pull/1085) | [CI/Build] Use mock backends for static-discovery e2e (part of #531) | Conflicts with `main`. |
| [1093](https://github.com/vllm-project/production-stack/pull/1093) | [Bugfix][Router] follow the batch module through the rename that moved it | Conflicts with `main`. A code owner approved it in September. |
| [1106](https://github.com/vllm-project/production-stack/pull/1106) | [Router][Feat] Add /reset_prefix_cache router passthrough | A file with personal notes, and black for one test file: [review](https://github.com/vllm-project/production-stack/pull/1106#pullrequestreview-6492775519). The change an owner asked for is made. |
| [1123](https://github.com/vllm-project/production-stack/pull/1123) | [Bugfix][Router] Orchestrated P/D router: route models without P/D pods normally | One word: [review](https://github.com/vllm-project/production-stack/pull/1123#pullrequestreview-6492765113). |
| [1172](https://github.com/vllm-project/production-stack/pull/1172) | Fix(operator): resolve infinite reconcile loop | It ends an endless loop in the operator. One remark: only the wanted resources are compared, so a limit that is removed from the custom resource stays on the Deployment. |
| [1176](https://github.com/vllm-project/production-stack/pull/1176) | [Bugfix][Router] Preserve fractional engine stats intervals | The sign-off check fails, because the sign-off has another mail address than the commits. |
| [1200](https://github.com/vllm-project/production-stack/pull/1200) | fix(helm): pin cache server image to v0.5.6 for lmcache_server | Only the generated `values.schema.json` is missing: [review](https://github.com/vllm-project/production-stack/pull/1200#pullrequestreview-6492772903). |
| [1216](https://github.com/vllm-project/production-stack/pull/1216) | [Doc][Bugfix] Fix the horizontal autoscaling tutorial setup | `observability/kube-prom-stack.yaml` would find no service of an installed release: [review](https://github.com/vllm-project/production-stack/pull/1216#pullrequestreview-6492771054). The rest corrects the autoscaling tutorial. |
| [1223](https://github.com/vllm-project/production-stack/pull/1223) | [CI] Pin CI Python to 3.12 to unblock Python Tests | Right, and needed first. The Python tests also need one line in `pyproject.toml`: see [RESULTS.md](RESULTS.md). |
| [1264](https://github.com/vllm-project/production-stack/pull/1264) | Capitalize Helm label | It would break `helm upgrade`. A variant works: [review](https://github.com/vllm-project/production-stack/pull/1264#pullrequestreview-6492765921). |
| [1271](https://github.com/vllm-project/production-stack/pull/1271) | [Bugfix][Router] Recheck KV placement and refresh endpoint load on failover | A question to the author: with the default of 0 reroute attempts, a stale choice uses up the only attempt, and the client gets a 503 although other replicas could serve. |

## Several for the same thing

One of each group is enough.

| What | Pull requests | How they differ |
|---|---|---|
| KV-aware routing: `/tokenize` off the event loop | [1069](https://github.com/vllm-project/production-stack/pull/1069), [1101](https://github.com/vllm-project/production-stack/pull/1101) | [1101](https://github.com/vllm-project/production-stack/pull/1101) also handles an empty engine list and has a test. |
| Average latency that never expires | [1110](https://github.com/vllm-project/production-stack/pull/1110), [1243](https://github.com/vllm-project/production-stack/pull/1243) | The one line of [1110](https://github.com/vllm-project/production-stack/pull/1110) is part of [1243](https://github.com/vllm-project/production-stack/pull/1243). |
| `/metrics` stops the router for 100 ms | [1168](https://github.com/vllm-project/production-stack/pull/1168), [1243](https://github.com/vllm-project/production-stack/pull/1243) | The same line. [1168](https://github.com/vllm-project/production-stack/pull/1168) also starts the measuring window, so the first reading isn't 0. |
| Numbers of data-parallel engines | [1121](https://github.com/vllm-project/production-stack/pull/1121), [1191](https://github.com/vllm-project/production-stack/pull/1191) | Same sums. [1121](https://github.com/vllm-project/production-stack/pull/1121) takes the mean of the cache use, [1191](https://github.com/vllm-project/production-stack/pull/1191) the maximum. [1121](https://github.com/vllm-project/production-stack/pull/1121) came first. |
| Aliases in uploads | [1144](https://github.com/vllm-project/production-stack/pull/1144), [1224](https://github.com/vllm-project/production-stack/pull/1224) | [1144](https://github.com/vllm-project/production-stack/pull/1144) came first and is smaller. [1224](https://github.com/vllm-project/production-stack/pull/1224) shares its helper with [1209](https://github.com/vllm-project/production-stack/pull/1209). |
| Average decoding length | [1054](https://github.com/vllm-project/production-stack/pull/1054), [1206](https://github.com/vllm-project/production-stack/pull/1206) | [1054](https://github.com/vllm-project/production-stack/pull/1054) came first, and conflicts with `main` now. |
| A scrape without any known metric | [1076](https://github.com/vllm-project/production-stack/pull/1076), [1226](https://github.com/vllm-project/production-stack/pull/1226) | [1076](https://github.com/vllm-project/production-stack/pull/1076) warns, [1226](https://github.com/vllm-project/production-stack/pull/1226) counts it as a failed scrape. |
| Paths that stay out of the access log | [979](https://github.com/vllm-project/production-stack/pull/979), [1187](https://github.com/vllm-project/production-stack/pull/1187) | [979](https://github.com/vllm-project/production-stack/pull/979) came first, [1187](https://github.com/vllm-project/production-stack/pull/1187) has tests and respects `--root-path`. |
| Tolerations for the router pod | [1002](https://github.com/vllm-project/production-stack/pull/1002), [1006](https://github.com/vllm-project/production-stack/pull/1006) | [1006](https://github.com/vllm-project/production-stack/pull/1006) is a draft with a chart test. |
| One `route_request` signature for all routers | [929](https://github.com/vllm-project/production-stack/pull/929), [1023](https://github.com/vllm-project/production-stack/pull/1023), [1159](https://github.com/vllm-project/production-stack/pull/1159) | [1159](https://github.com/vllm-project/production-stack/pull/1159) is the rebase of [1023](https://github.com/vllm-project/production-stack/pull/1023). |
| Swagger page with request bodies | [672](https://github.com/vllm-project/production-stack/pull/672), [1063](https://github.com/vllm-project/production-stack/pull/1063) | [672](https://github.com/vllm-project/production-stack/pull/672) is the older and larger one. Both conflict with `main`. |
| KV-aware routing for chat requests | [484](https://github.com/vllm-project/production-stack/pull/484), [1045](https://github.com/vllm-project/production-stack/pull/1045) | [484](https://github.com/vllm-project/production-stack/pull/484) is from 2025; its LMCache update is long done. |

## Already on main

| Pull request | Title | Where |
|---|---|---|
| [45](https://github.com/vllm-project/production-stack/pull/45) | Update router service type | `routerSpec.serviceType` |
| [151](https://github.com/vllm-project/production-stack/pull/151) | [Feat] Add advanced Kubernetes configuration options for router deployment | `routerSpec.affinity`, `servicemonitor-router.yaml` |
| [239](https://github.com/vllm-project/production-stack/pull/239) | [Feat] Prefix-aware routing and load balancing | `PrefixAwareRouter` |
| [421](https://github.com/vllm-project/production-stack/pull/421) | [Feat]: enhance fault resilience via retries | `--max-instance-failover-reroute-attempts` |
| [437](https://github.com/vllm-project/production-stack/pull/437) | [Feat][Router] Proposal Use Kubernetes Service DNS for Engine Discovery | `K8sServiceNameServiceDiscovery` |
| [464](https://github.com/vllm-project/production-stack/pull/464) | [Feat]: Add extraVolumeMount for initContainer | `initContainer.extraVolumeMounts`. A list of pull secrets is still missing there |
| [542](https://github.com/vllm-project/production-stack/pull/542) | [Feat]: add transcriptions route | `/v1/audio/transcriptions` |
| [567](https://github.com/vllm-project/production-stack/pull/567) | [Feat] add api for speech and image | `/v1/audio/speech`, `/v1/images/generations` |
| [591](https://github.com/vllm-project/production-stack/pull/591) | resolve problem dynamic config | `dynamic_config.py` passes `app` |
| [643](https://github.com/vllm-project/production-stack/pull/643) | [Feat][Router] Add simple request migration for vLLM failure | `--max-instance-failover-reroute-attempts` |
| [677](https://github.com/vllm-project/production-stack/pull/677) | [Bugfix] cache server yaml err | the chart starts `lmcache_server` |
| [736](https://github.com/vllm-project/production-stack/pull/736) | [Bugfix] Added NULL check for session_key in KvawareRouter | `extract_session_id` |
| [753](https://github.com/vllm-project/production-stack/pull/753) | feat: pass engineLabels to workerGroup | `chart.engineLabels` in `ray-cluster.yaml` |
| [870](https://github.com/vllm-project/production-stack/pull/870) | [FEAT][Helm] Add configurable NodePort support for router service | `routerSpec.nodePort` |
| [887](https://github.com/vllm-project/production-stack/pull/887) | [Doc] Fix a broken relative link in the observability README | nothing is left of the change after merging it |
| [950](https://github.com/vllm-project/production-stack/pull/950) | [Bugfix] Fix /v1/audio/transcriptions endpoint when not using roundrobin | since [1021](https://github.com/vllm-project/production-stack/issues/1021). New is only a `session_id` form field |
| [977](https://github.com/vllm-project/production-stack/pull/977) | [Build][Router] Bump lmcache to 0.4.7 and vllm to 0.22.0 | LMCache 0.5.6, vLLM 0.32.0 |
| [1001](https://github.com/vllm-project/production-stack/pull/1001) | [Bugfix][Router] release request-stats slot in finally, not just on success | `finally` in `request.py` |
| [1020](https://github.com/vllm-project/production-stack/pull/1020) | fix: await router.route_request and pass request_json in proxy_multipart_request [FaaFyfxR9WAQrL7FcAgEHJvztd8cVMxvjHRS55rw1nwH] | since [1021](https://github.com/vllm-project/production-stack/issues/1021) |
| [1037](https://github.com/vllm-project/production-stack/pull/1037) | [Router][Bugfix] prefixaware: accept token-id prompts | prompts that aren't strings become JSON |
| [1058](https://github.com/vllm-project/production-stack/pull/1058) | [Bugfix] Use TCP liveness probe for LMCache server | the TCP check. A README correction is left |
| [1066](https://github.com/vllm-project/production-stack/pull/1066) | fix: Use per-model tokenizer in KvawareRouter for multi-model setups | `_get_tokenizer` keeps one per model |
| [1080](https://github.com/vllm-project/production-stack/pull/1080) | [Bugfix][Router] Use supplied timestamp for avg_latency and drop completed request maps | `on_request_complete`. What is left is [1206](https://github.com/vllm-project/production-stack/pull/1206) |
| [1114](https://github.com/vllm-project/production-stack/pull/1114) | [Bugfix] Use a TCP socket liveness probe for the LMCache cache server | the TCP check |

## Needs a maintainer's decision

New features, changed defaults and proposals. Most of the large ones were not read in full.

| Pull request | What there is to decide |
|---|---|
| [522](https://github.com/vllm-project/production-stack/pull/522) | An admin token in the release workflow |
| [626](https://github.com/vllm-project/production-stack/pull/626) | A queue in the router. With [876](https://github.com/vllm-project/production-stack/pull/876) and [905](https://github.com/vllm-project/production-stack/pull/905) there are three |
| [711](https://github.com/vllm-project/production-stack/pull/711) | A limit for the prefix tree, which grows for ever (issue [687](https://github.com/vllm-project/production-stack/issues/687)). The owners discussed side effects in September 2025; conflicts with `main` |
| [841](https://github.com/vllm-project/production-stack/pull/841) | Prefill/decode in the operator, 5,181 lines |
| [876](https://github.com/vllm-project/production-stack/pull/876) | Proposal for a queue in the router |
| [890](https://github.com/vllm-project/production-stack/pull/890) | Only long prompts through prefill/decode |
| [905](https://github.com/vllm-project/production-stack/pull/905) | First part of a queue in the router; conflicts with `main` |
| [912](https://github.com/vllm-project/production-stack/pull/912) | Reasoning effort per alias |
| [913](https://github.com/vllm-project/production-stack/pull/913) | Prefill/decode routing over NIXL |
| [919](https://github.com/vllm-project/production-stack/pull/919) | Dependabot: ten GitHub actions |
| [939](https://github.com/vllm-project/production-stack/pull/939) | Retries with growing pauses, off by default; conflicts with `main` |
| [951](https://github.com/vllm-project/production-stack/pull/951) | Counts how often a routing logic falls back |
| [978](https://github.com/vllm-project/production-stack/pull/978) | One set-up with llama.cpp and LiteLLM; its commit isn't signed off |
| [1007](https://github.com/vllm-project/production-stack/pull/1007) | Several nodes without Ray (issue [930](https://github.com/vllm-project/production-stack/issues/930)); conflicts with `main` |
| [1010](https://github.com/vllm-project/production-stack/pull/1010) | A SECURITY.md after the vLLM model |
| [1041](https://github.com/vllm-project/production-stack/pull/1041) | A rewritten tutorial on models from a volume |
| [1067](https://github.com/vllm-project/production-stack/pull/1067) | More detail in the log when a body isn't valid JSON; the answer to the client changes too |
| [1079](https://github.com/vllm-project/production-stack/pull/1079) | Separate requests and limits in the operator, 2,240 lines |
| [1081](https://github.com/vllm-project/production-stack/pull/1081) | A second chart for the operator, 3,380 lines |
| [1082](https://github.com/vllm-project/production-stack/pull/1082) | Timeouts from environment variables. [983](https://github.com/vllm-project/production-stack/pull/983), [1075](https://github.com/vllm-project/production-stack/pull/1075) and [1127](https://github.com/vllm-project/production-stack/pull/1127) solve parts of it in other ways |
| [1086](https://github.com/vllm-project/production-stack/pull/1086) | GPU requests through DRA; an owner is in the middle of the review |
| [1100](https://github.com/vllm-project/production-stack/pull/1100) | One image registry for the whole chart (issue [785](https://github.com/vllm-project/production-stack/issues/785)) |
| [1159](https://github.com/vllm-project/production-stack/pull/1159) | One `route_request` signature for all routers; changes an interface |
| [1180](https://github.com/vllm-project/production-stack/pull/1180) | Security context fields in two operator resources |
| [1182](https://github.com/vllm-project/production-stack/pull/1182) | Stricter container defaults, also for existing installations |
| [1186](https://github.com/vllm-project/production-stack/pull/1186) | A Grafana dashboard for the router |
| [1188](https://github.com/vllm-project/production-stack/pull/1188) | Dependabot for Python packages |
| [1194](https://github.com/vllm-project/production-stack/pull/1194) | A fixed order for `/v1/models`; changes which model comes first |
| [1196](https://github.com/vllm-project/production-stack/pull/1196) | Restarts engines that die at start-up in the GPU test |
| [1199](https://github.com/vllm-project/production-stack/pull/1199) | LMCache's multi-process mode in the operator, 10,600 lines |
| [1201](https://github.com/vllm-project/production-stack/pull/1201) | Proposal: routing by tenant |
| [1202](https://github.com/vllm-project/production-stack/pull/1202) | Proposal: moving a running request to another engine (roadmap [855](https://github.com/vllm-project/production-stack/issues/855)) |
| [1222](https://github.com/vllm-project/production-stack/pull/1222) | The new `lmcache server` command. [1200](https://github.com/vllm-project/production-stack/pull/1200) pins the old image instead |
| [1225](https://github.com/vllm-project/production-stack/pull/1225) | Routing from KV events, built on [1199](https://github.com/vllm-project/production-stack/pull/1199), 9,771 lines |
| [1250](https://github.com/vllm-project/production-stack/pull/1250) | Azure registry and blob storage, first half of issue [1249](https://github.com/vllm-project/production-stack/issues/1249) |
| [1251](https://github.com/vllm-project/production-stack/pull/1251) | Azure blob storage for LoRA adapters, second half |
| [1259](https://github.com/vllm-project/production-stack/pull/1259) | An opt-in `/ready` endpoint (issue [1258](https://github.com/vllm-project/production-stack/issues/1258)) |
| [1267](https://github.com/vllm-project/production-stack/pull/1267) | Azure Files in the AKS tutorial |

## Drafts and older ones

| Pull request | Title | Last change | State |
|---|---|---|---|
| [145](https://github.com/vllm-project/production-stack/pull/145) | feat: Add router ingress tutorial | 2025-03-20 | – |
| [213](https://github.com/vllm-project/production-stack/pull/213) | [FEAT] support weighted round robin routing | 2025-03-09 | conflicts |
| [240](https://github.com/vllm-project/production-stack/pull/240) | [FEAT] Integrate the router with Envoy through extproc | 2025-05-05 | draft, conflicts |
| [251](https://github.com/vllm-project/production-stack/pull/251) | [Feat] Add P2P KV Cache Sharing | 2025-04-17 | draft, conflicts |
| [293](https://github.com/vllm-project/production-stack/pull/293) | [FEAT] Add `nodeSelector` to modelSpec | 2025-03-26 | conflicts |
| [316](https://github.com/vllm-project/production-stack/pull/316) | feat: add granian as a new http frontend | 2025-03-22 | conflicts |
| [319](https://github.com/vllm-project/production-stack/pull/319) | feat: propose gpu and cache aware controller design | 2025-04-06 | – |
| [340](https://github.com/vllm-project/production-stack/pull/340) | [Feat] Support basic disaggregated prefill (vLLM v0) | 2025-04-08 | draft, conflicts |
| [342](https://github.com/vllm-project/production-stack/pull/342) | [CI] Run functionality tests with CPU Docker | 2025-04-01 | conflicts |
| [349](https://github.com/vllm-project/production-stack/pull/349) | [Feat] Adding QoE-based Scheduler for Disaggregated Prefill | 2025-04-07 | draft, conflicts |
| [350](https://github.com/vllm-project/production-stack/pull/350) | [Misc] improve command check | 2025-04-07 | conflicts |
| [392](https://github.com/vllm-project/production-stack/pull/392) | ci(workflow): Refine Functionality Test Scope to Focus on Router Image and Helm Chart | 2025-06-05 | draft, conflicts |
| [417](https://github.com/vllm-project/production-stack/pull/417) | [Router][Feat] Enhance K8s service discovery to support all models per engine pod | 2025-05-12 | draft, conflicts |
| [427](https://github.com/vllm-project/production-stack/pull/427) | [Misc] fix values.schema.json so it does not contradict to examples from tutorials/assets/*.yaml | 2025-06-27 | conflicts |
| [558](https://github.com/vllm-project/production-stack/pull/558) | [Router] Request Time Tracking Router | 2025-08-05 | conflicts |
| [562](https://github.com/vllm-project/production-stack/pull/562) | [CI/Build] Stress tests on router with round-robin | 2025-07-09 | conflicts |
| [566](https://github.com/vllm-project/production-stack/pull/566) | [Router] Request Load Balancing, KVAware Router | 2025-07-17 | conflicts |
| [669](https://github.com/vllm-project/production-stack/pull/669) | [Feat][PD] lastest PD support from LMCache with NIXL | 2025-09-23 | conflicts |
| [670](https://github.com/vllm-project/production-stack/pull/670) | [Feat][Router] Add TTFT Routing | 2025-09-25 | draft, conflicts |
| [675](https://github.com/vllm-project/production-stack/pull/675) | [Misc] Add Makefile to run full pipeline with a single command | 2025-09-12 | – |
| [689](https://github.com/vllm-project/production-stack/pull/689) | feat: allow for configuration of number of uvicorn workers | 2026-02-19 | conflicts |
| [705](https://github.com/vllm-project/production-stack/pull/705) | [Bugfix][Router] use model_type instead of model_label | 2025-09-24 | conflicts |
| [776](https://github.com/vllm-project/production-stack/pull/776) | feat(router): use aiohttp session for health checks | 2026-03-06 | conflicts |
| [920](https://github.com/vllm-project/production-stack/pull/920) | [Feat][Router]: allow healthchecks to be disabled by models | 2026-04-23 | draft, conflicts |
| [921](https://github.com/vllm-project/production-stack/pull/921) | [Feat][Router]: add fallback model support | 2026-04-17 | draft, conflicts |
| [984](https://github.com/vllm-project/production-stack/pull/984) | feat(router): support max_instance_failover_reroute_attempts in dynamic config | 2026-06-30 | draft, conflicts |
| [1241](https://github.com/vllm-project/production-stack/pull/1241) | [Feat][Router] Orchestrated P/D: fail over to another prefill/decode endpoint | 2026-11-25 | draft |
| [1242](https://github.com/vllm-project/production-stack/pull/1242) | [Feat][Router] Orchestrated P/D: circuit breaker for failing endpoints | 2026-11-25 | draft |
