"""Makes the table of the load test from 2_load.jsonl.   table_load.py FILE"""
import json
import sys

rows = [json.loads(x) for x in open(sys.argv[1], encoding="utf-8")]
print("| Routing | Tree | Requests per run | Failed | Median time to first token, ms (each run) | 95th percentile, ms (each run) | Requests on A / B | Prefix cache hits |")
print("|---|---|---|---|---|---|---|---|")
for logic in dict.fromkeys(r["logic"] for r in rows):
    for tree in dict.fromkeys(r["tree"] for r in rows):
        mine = sorted((r for r in rows if r["logic"] == logic and r["tree"] == tree), key=lambda r: r["round"])
        if not mine:
            continue
        sent = [sum(r["routed"].values()) for r in mine]
        # A request counts as good only if the router says `success` and the engine finished it by itself (`length` or `stop`).
        good = [min(r["router_statuses"].get("success", 0), sum(v for k, v in r["engine_finish_reasons"].items() if k in ("length", "stop"))) for r in mine]
        failed = sum(max(s - g, r["failed_in_the_client"], int(r["router_errors_total"] or 0)) for s, g, r in zip(sent, good, mine))
        print("|", " | ".join([f"`{logic}`", tree, " / ".join(map(str, sent)), str(int(failed)), " / ".join(f"{r['ttft_ms']['median']:.0f}" for r in mine), " / ".join(f"{r['ttft_ms']['p95']:.0f}" for r in mine),
                                " , ".join(f"{r['routed']['A']}/{r['routed']['B']}" for r in mine), " / ".join(f"{100 * r['prefix_hit_rate']:.0f} %" for r in mine)]), "|")
print()
print("runs", len(rows), "| requests", sum(sum(r["routed"].values()) for r in rows), "| sessions on two engines", sum(r["sessions_on_two_engines"] for r in rows if r["logic"] == "session"), "| errors in the router logs", sum(r["errors_in_log"] for r in rows),
      "| answers without a token", sum(r["answers without a token"] for r in rows), "| exit codes", {r["exit_code"] for r in rows}, "| still open at the end", {r["still_running_at_the_end"] for r in rows})
