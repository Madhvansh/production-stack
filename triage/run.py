"""Runs the project's own checks on open pull requests, each merged into today's main.

    python3 -I triage/run.py plan     reads selection.txt, merges every entry in memory, decides which checks it needs
    python3 -I triage/run.py check    builds the merged tree again and runs one check (the job comes in $JOB)

An entry of selection.txt is one of
    0               main alone
    1092            one pull request
    1092+1101       several, merged one after another
    @ready          a named list from sets.json, merged one after another
    1223+line       with patches/line.patch on top
    1223:full       only the named checks (lint, python, router, helm, upgrade, operator, full)

Only a clone in the runner's temporary folder is touched, and nothing is pushed.
"""

import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET

HERE = pathlib.Path(__file__).resolve().parent
UPSTREAM = "https://github.com/vllm-project/production-stack.git"
TEMP = pathlib.Path(os.environ.get("RUNNER_TEMP") or tempfile.mkdtemp())
STACK = TEMP / "stack"
RUFF = "ruff==0.15.19"  # the version of the project's pre-commit.yml
CHECKS = ("lint", "python", "router", "helm", "upgrade", "operator", "full")
WHO = {f"GIT_{a}_{b}": v for a in ("AUTHOR", "COMMITTER") for b, v in (("NAME", "triage"), ("EMAIL", "triage@localhost"))}


def run(args, cwd=None, minutes=20, env=None):
    """Runs a command. Returns (exit code, output of both streams)."""
    try:
        done = subprocess.run(
            args, cwd=cwd, text=True, encoding="utf-8", errors="replace", timeout=60 * minutes,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env={**os.environ, **(env or {})},
        )
        return done.returncode, done.stdout
    except subprocess.TimeoutExpired as error:
        return 124, f"{error.stdout or ''}\nstopped after {minutes} minutes"


def git(*args, env=None):
    done = subprocess.run(["git", *args], cwd=STACK, text=True, encoding="utf-8", capture_output=True, env={**os.environ, **WHO, **(env or {})})
    if done.returncode:
        sys.exit(f"git {' '.join(args)[:200]}: {done.stderr}")
    return done.stdout.strip()


def tail(text, lines=40):
    text = re.sub(r"\x1b\[[0-9;]*[A-Za-z]", "", text)
    return "\n".join(text.rstrip().split("\n")[-lines:])[-6000:]


# ---------------------------------------------------------------- merging


def merge(main, heads, patches):
    """Merges the heads into main one after another, without a checkout. Returns (commit, problem)."""
    commit = main
    for number, head in heads:
        done = subprocess.run(
            ["git", "merge-tree", "--write-tree", "--name-only", "--no-messages", commit, head],
            cwd=STACK, text=True, capture_output=True,
        )
        lines = done.stdout.split("\n")
        if done.returncode == 1:
            return None, f"{number} conflicts in {', '.join(sorted({x for x in lines[1:] if x}))}"
        if done.returncode:
            sys.exit(done.stderr)
        commit = git("commit-tree", lines[0], "-p", commit, "-p", head, "-m", f"Merge pull request {number}")
    for name in patches:
        index = {"GIT_INDEX_FILE": str(TEMP / f"index-{os.getpid()}")}
        git("read-tree", commit, env=index)
        git("apply", "--cached", str(HERE / "patches" / f"{name}.patch"), env=index)
        commit = git("commit-tree", git("write-tree", env=index), "-p", commit, "-m", f"Apply {name}.patch")
    return commit, None


def read(entry, sets):
    """Splits an entry into (numbers, patches, forced checks)."""
    body, _, forced = entry.partition(":")
    numbers, patches = [], []
    for part in body.split("+"):
        if part.startswith("@"):
            numbers += sets[part[1:]]
        elif part.isdigit():
            numbers += [int(part)] if int(part) else []
        else:
            patches.append(part)
    checks = [c for c in forced.split(",") if c]
    assert all(c in CHECKS for c in checks), entry
    return numbers, patches, checks


def needed(changed):
    checks = ["lint"]
    if any(re.match(r"src/|pyproject\.toml$|uv\.lock$", f) for f in changed):
        checks.append("python")
    if any(re.match(r"src/vllm_router/|pyproject\.toml$|uv\.lock$", f) for f in changed):
        checks.append("router")
    if any(f.startswith("helm/") for f in changed):
        checks += ["helm", "upgrade"]
    if any(f.startswith("operator/") for f in changed):
        checks.append("operator")
    return checks


def plan():
    lines = (HERE / "selection.txt").read_text(encoding="utf-8").split("\n")
    entries = [x for line in lines if not line.startswith("#") for x in line.split()]
    sets = json.loads((HERE / "sets.json").read_text(encoding="utf-8"))
    parsed = [(entry, *read(entry, sets)) for entry in entries]
    numbers = sorted({n for _, ns, _, _ in parsed for n in ns})
    assert not run(["git", "clone", "--quiet", "--no-checkout", UPSTREAM, str(STACK)])[0]
    if numbers:
        git("fetch", "--quiet", "origin", *[f"refs/pull/{n}/head:refs/pr/{n}" for n in numbers])
    main = git("rev-parse", "origin/main")
    work, stopped = [], []
    for entry, ns, patches, forced in parsed:
        heads = [[n, git("rev-parse", f"refs/pr/{n}")] for n in ns]
        commit, problem = merge(main, heads, patches)
        if problem:
            stopped.append({"entry": entry, "check": "merge", "ok": False, "summary": problem, "heads": heads})
            continue
        changed = git("diff", "--name-only", main, commit).split("\n") if ns or patches else ["src/vllm_router/", "helm/", "operator/"]
        ci = git("show", f"{commit}:.github/workflows/ci.yml")
        found = re.search(r'^\s+python-version: "?([\d.]+)"?$', ci, re.M)
        work.append({"entry": entry.partition(":")[0], "heads": heads, "patches": patches, "checks": forced or needed(changed), "python": found[1] if found else ""})
    jobs = []
    for check in CHECKS:
        mine = [w for w in work if check in w["checks"]]
        # Formatting and chart checks run no code of the pull requests, so several can share a machine.
        size = {"lint": 12, "helm": 20, "upgrade": 24}.get(check, 1)
        for i in range(0, len(mine), size):
            part = mine[i:i + size]
            name = f"{part[0]['entry']} {check}" if len(part) == 1 else f"{check}, {len(part)} entries from {part[0]['entry']}"
            jobs.append({
                "id": len(jobs), "name": name, "check": check, "main": main,
                "runner": "ubuntu-latest" if check == "full" else "ubuntu-24.04",
                # As in the pull request's own ci.yml for the full installation, 3.12 for the light one.
                "python": part[0]["python"] if check == "full" else "3.12",
                "work": [{k: w[k] for k in ("entry", "heads", "patches")} for w in part],
            })
    assert len(jobs) <= 256, f"{len(jobs)} jobs, GitHub allows 256"
    pathlib.Path("results.json").write_text(json.dumps({"main": main, "stopped": stopped, "jobs": jobs}, indent=1), encoding="utf-8")
    print(f"main {main}, {len(work)} entries, {len(jobs)} jobs, {len(stopped)} that don't merge")
    for s in stopped:
        print(f"  {s['entry']}: {s['summary']}")
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as out:
            out.write(f"jobs={json.dumps(jobs)}\n")
    show([{**s, "seconds": 0} for s in stopped])


# ---------------------------------------------------------------- checks


def tests(path):
    """Reads a JUnit file. Returns (counts, names of the tests that did not pass). Skipped tests are named in the counts."""
    if not path.exists():
        return None, []
    counts, bad = {"passed": 0, "failed": 0, "skipped": 0, "skipped_tests": []}, []
    for case in ET.parse(path).getroot().iter("testcase"):
        kinds = {child.tag for child in case}
        if kinds & {"failure", "error"}:
            counts["failed"] += 1
            bad.append(f"{case.get('classname')}::{case.get('name')}")
        elif "skipped" in kinds:
            counts["skipped"] += 1
            counts["skipped_tests"].append(f"{case.get('classname')}::{case.get('name')}")
        else:
            counts["passed"] += 1
    return counts, bad


def without_the_change(tree, main, is_test):
    """Puts main's version of everything but the tests into the tree. Returns the changed test files."""
    listed = run(["git", "diff", "--no-renames", "--name-status", main, "HEAD"], cwd=tree)[1]
    changed = [line.split("\t") for line in listed.split("\n") if line]
    kept = []
    for status, name in changed:
        if is_test(name):
            if status != "D":
                kept.append(name)
        elif status == "A":
            (tree / name).unlink(missing_ok=True)
        else:
            assert not run(["git", "checkout", "--quiet", main, "--", name], cwd=tree)[0]
    return kept


def lint(tree, entry, main):
    a, ruff = run(["uvx", RUFF, "check", "src"], cwd=tree)
    b, hooks = run(["uvx", "--python", "3.12", "pre-commit", "run", "--all-files", "--show-diff-on-failure"], cwd=tree)
    failed = re.findall(r"^(.+?)\.{3,}.*Failed$", re.sub(r"\x1b\[[0-9;]*m", "", hooks), re.M)
    files = run(["git", "diff", "--name-only"], cwd=tree)[1].split()
    if a == 0 and b == 0:
        return True, "passes", {}, ""
    notes = (["ruff"] if a else []) + failed
    return False, f"fails: {', '.join(notes) or 'did not run'}" + (f" (would change {', '.join(files)})" if files else ""), {"hooks": failed, "files": files}, tail(ruff if a else "", 30) + "\n" + tail(hooks, 90)


def install(tree):
    a, out = run(["uv", "venv", "--quiet", "--python", "3.12"], cwd=tree)
    # setup-uv leaves an environment of its own switched on, so name the right one.
    b, more = run(["uv", "pip", "install", "--quiet", "--python", ".venv/bin/python", "--editable", ".", "--group", "test", "httpx>=0.28.1"], cwd=tree)
    return a or b, out + more


def own_tests(tree, entry, main, data):
    """Runs the test files of the pull request once more without the rest of it, to see that they fail."""
    if not entry["heads"]:
        return ""
    files = [f for f in without_the_change(tree, main, lambda n: n.startswith("src/tests/")) if re.search(r"(^|/)test_[^/]*\.py$", f)]
    if not files:
        return "; no tests of its own"
    _, old = run([str(tree / ".venv/bin/python"), "-m", "pytest", "-q", f"--junitxml={TEMP}/old.xml", *files], cwd=tree, minutes=4)
    before, broken = tests(TEMP / "old.xml")
    data["without_the_change"] = {"files": files, "counts": before, "failing": broken, "tail": tail(old, 12)}
    return f"; its test files without the change: {before['failed']} fail, {before['passed']} pass" if before else "; its test files don't finish in 4 minutes without the change"


def python(tree, entry, main):
    # The project installs the router with all extras (vLLM, LMCache, CUDA). The tests don't need them:
    # on main both ways run the same tests.
    code, out = install(tree)
    if code:
        return False, "the light installation fails", {}, tail(out)
    pytest = [str(tree / ".venv/bin/python"), "-m", "pytest", "-q"]
    code, out = run([*pytest, f"--junitxml={TEMP}/all.xml"], cwd=tree)
    counts, bad = tests(TEMP / "all.xml")
    if counts is None:
        return False, "the tests don't start", {}, tail(out)
    data = {"all": counts, "failing": bad}
    text = f"{counts['passed']} passed" + (f", {counts['failed']} failed" if bad else "") + (f", {counts['skipped']} skipped" if counts["skipped"] else "")
    text += own_tests(tree, entry, main, data)
    return code == 0, text, data, "" if code == 0 else tail(out, 70)


def full(tree, entry, main):
    """The two commands of the project's ci.yml."""
    started = time.time()
    code, out = run(["uv", "sync", "--all-extras", "--all-groups"], cwd=tree, minutes=30)
    if code:
        return False, f"`uv sync --all-extras --all-groups` fails after {time.time() - started:.0f} s", {}, tail(out, 60)
    packages = len(re.findall(r"^ \+ ", out, re.M))
    version = run([str(tree / ".venv/bin/python"), "--version"])[1].strip()
    code, out = run(["uv", "run", "pytest", f"--junitxml={TEMP}/full.xml"], cwd=tree, minutes=20)
    counts, bad = tests(TEMP / "full.xml")
    if counts is None:
        return False, "the tests don't start", {}, tail(out, 60)
    data = {"all": counts, "failing": bad}
    text = f"{packages} packages on {version}; {counts['passed']} passed, {counts['failed']} failed, {counts['skipped']} skipped"
    text += own_tests(tree, entry, main, data)
    return code == 0, text, data, "" if code == 0 else tail(out, 70)


def router(tree, entry, main):
    code, out = install(tree)
    if code:
        return False, "the light installation fails", {}, tail(out)
    code, out = run(["bash", str(HERE / "router.sh"), str(tree), str(TEMP)], minutes=8)
    found = re.search(r"^RESULT (\d+) answered, (\d+) failed, (\d+) errors", out, re.M)
    if not found:
        return False, "the router did not start or the load did not run", {}, tail(out, 60)
    a, f, e = map(int, found.groups())
    ok = a >= 400 and not f and not e
    return ok, f"{a} requests answered, {f} failed, {e} errors in the router's log", {"answered": a, "failed": f, "errors": e}, "" if ok else tail(out, 60)


def helm(tree, entry, main):
    plugins = run(["helm", "plugin", "list"])[1]
    if "unittest" not in plugins:
        assert not run(["helm", "plugin", "install", "https://github.com/helm-unittest/helm-unittest", "--version", "v1.2.1"])[0]
        assert not run(["helm", "plugin", "install", "https://github.com/losisin/helm-values-schema-json", "--version", "v2.3.1"])[0]

    def count(text):
        found = re.search(r"^Tests:\s+(?:(\d+) failed, )?(?:(\d+) errored, )?(?:(\d+) passed, )?(\d+) total", re.sub(r"\x1b\[[0-9;]*m", "", text), re.M)
        return {"failed": int(found[1] or 0) + int(found[2] or 0), "passed": int(found[3] or 0)} if found else None

    a, lint_out = run(["helm", "lint", "helm"], cwd=tree)
    b, unit = run(["helm", "unittest", "helm"], cwd=tree)
    c, made = run(["helm", "schema", "--use-helm-docs"], cwd=tree / "helm")
    stale = run(["git", "diff", "--exit-code", "--", "helm/values.schema.json"], cwd=tree)
    counts, notes = count(unit), []
    notes.append(f"{counts['passed']} chart tests passed" + (f", {counts['failed']} failed" if counts["failed"] else "") if counts else "the chart tests don't start")
    notes += ["`helm lint` fails"] if a else []
    notes += ["`values.schema.json` doesn't match `values.yaml`"] if stale[0] or c else []
    data = {"all": counts, "lint": a, "schema": stale[0] or c}
    ok = not (a or b or c or stale[0])
    if entry["heads"]:
        run(["git", "checkout", "--quiet", "HEAD", "--", "helm/values.schema.json"], cwd=tree)
        files = [f for f in without_the_change(tree, main, lambda n: n.startswith("helm/tests/")) if f.endswith("_test.yaml")]
        if files:
            before = count(run(["helm", "unittest", "helm", *[x for f in files for x in ("-f", f.removeprefix("helm/"))]], cwd=tree)[1])
            data["without_the_change"] = {"files": files, "counts": before}
            notes.append(f"its test files without the change: {before['failed']} fail, {before['passed']} pass" if before else "its test files don't start without the change")
    return ok, "; ".join(notes), data, "" if ok else "\n".join([tail(lint_out, 15) if a else "", tail(unit, 60) if b else "", tail(made + stale[1], 60) if stale[0] or c else ""])


# Three of the project's own examples: an engine with the router, one with LMCache and a volume, one with the cache server.
EXAMPLES = ("01-minimal-example", "05-cpu-offloading", "06-shared-storage")
WITHOUT = [x for name in ("kube-prometheus-stack", "prometheus-adapter", "k8s-aibom") for x in ("--set", f"{name}.enabled=false")]


def upgrade(tree, entry, main):
    """Installs main's chart in an empty cluster, then upgrades it to the merged one.

    The nodes have no GPU, so the pods never start. What counts is whether Kubernetes accepts every object."""
    base = TEMP / "base"
    if not base.exists():
        code, out = run(["kind", "create", "cluster", "--wait", "120s"], minutes=5)
        assert not code, out
        git("worktree", "add", "--quiet", "--detach", str(base), main)
        code, out = run(["helm", "dependency", "build", "helm"], cwd=base)
        assert not code, out
    code, out = run(["helm", "dependency", "build", "helm"], cwd=tree)
    if code:
        return False, "the chart's dependencies can't be fetched", {}, tail(out)
    refused, kinds, log, labels = [], set(), [], {}

    def services(name):
        """How many Services each spelling of the label finds. Helm writes its own into every object it installs."""
        return {value: len(run(["kubectl", "get", "services", "--namespace", name, "--selector", f"app.kubernetes.io/managed-by in ({value})", "--output", "name"])[1].split()) for value in ("Helm", "helm")}

    for example in EXAMPLES:
        name = f"{entry['entry'].replace('+', '-').replace('@', '')}-{example[:2]}".lower()
        name = f"t{name}"
        rest = ["helm", "--namespace", name, "--values", str(base / f"tutorials/assets/values-{example}.yaml"), *WITHOUT]
        code, out = run(["helm", "install", name, *rest, "--create-namespace"], cwd=base)
        if code:
            return False, f"main's own chart can't be installed with values-{example}.yaml", {}, tail(out)
        labels[example] = {"installed": services(name)}
        code, out = run(["helm", "upgrade", name, *rest], cwd=tree)
        labels[example]["upgraded"] = services(name)
        if code:
            refused.append(example)
            log.append(out)
        kinds |= set(run(["kubectl", "get", "deployments", "--namespace", name, "--output", "jsonpath={.items[*].metadata.name}"])[1].replace(name, "").split())
        run(["helm", "uninstall", name, "--namespace", name])
    data = {"refused": refused, "deployments": sorted(kinds), "services_by_managed_by": labels}
    print("Services found by the label app.kubernetes.io/managed-by:", json.dumps(labels), flush=True)
    if refused:
        return False, f"`helm upgrade` from main is refused with {len(refused)} of {len(EXAMPLES)} examples", data, tail("\n".join(log), 40)
    return True, f"`helm upgrade` from main works with {len(EXAMPLES)} examples", data, ""


def operator(tree, entry, main):
    """Six tests fail on main itself, so main runs too and only new failures count."""

    def go(where):
        code, out = run(["make", "-C", "operator", "test"], cwd=where, minutes=18)
        plain = re.sub(r"\x1b\[[0-9;]*m", "", out)
        failing = sorted({x.strip() for x in re.findall(r"^\s*\[FAIL\].*$", plain, re.M)})
        ran = sum(int(x) for x in re.findall(r"^Ran (\d+) of \d+ Specs", plain, re.M))
        return code, failing, ran, out

    base = TEMP / "main"
    git("worktree", "add", "--quiet", "--detach", str(base), main)
    c0, f0, r0, o0 = go(base)
    c1, f1, r1, o1 = go(tree)
    new = [x for x in f1 if x not in f0]
    # A build error leaves no list of failing tests, so it has to be told apart from a clean run.
    broken = bool(c1 and not f1)
    files = run(["git", "diff", "--name-only"], cwd=tree)[1].split()
    ok = not new and not broken
    text = "the operator tests don't start" if broken else f"{r1} specs, {len(f1)} fail (on main {len(f0)} of {r0}), {len(new)} new"
    if files:
        text += f"; `make manifests generate fmt` changes {', '.join(files)}"
    return ok, text, {"main": f0, "with": f1, "new": new, "ran": r1, "generated": files}, "" if ok else tail(o1, 70)


def check():
    job = json.loads(os.environ["JOB"])
    assert not run(["git", "clone", "--quiet", "--no-checkout", UPSTREAM, str(STACK)])[0]
    results = []
    for i, entry in enumerate(job["work"]):
        started = time.time()
        if entry["heads"]:
            git("fetch", "--quiet", "origin", *[head for _, head in entry["heads"]])
        commit, problem = merge(job["main"], entry["heads"], entry["patches"])
        assert not problem, problem
        tree = TEMP / f"tree-{i}"
        git("worktree", "add", "--quiet", "--detach", str(tree), commit)
        ok, summary, data, log = globals()[job["check"]](tree, entry, job["main"])
        results.append({"entry": entry["entry"], "check": job["check"], "ok": ok, "summary": summary, "data": data, "tail": log, "heads": entry["heads"], "main": job["main"], "seconds": round(time.time() - started)})
        print(f"===== {entry['entry']} {job['check']}: {'ok' if ok else 'NOT OK'}, {summary}", flush=True)
        if log:
            print(log, flush=True)
    pathlib.Path("results.json").write_text(json.dumps(results, indent=1), encoding="utf-8")
    show(results)
    sys.exit(0 if all(r["ok"] for r in results) else 1)


def show(results):
    target = os.environ.get("GITHUB_STEP_SUMMARY")
    if target and results:
        with open(target, "a", encoding="utf-8") as out:
            out.write("| Entry | Check | Result | Seconds |\n|---|---|---|---:|\n")
            for r in results:
                out.write(f"| {r['entry']} | {r['check']} | {'✅' if r['ok'] else '❌'} {r['summary']} | {r['seconds']} |\n")


if __name__ == "__main__":
    {"plan": plan, "check": check}[sys.argv[1]]()
