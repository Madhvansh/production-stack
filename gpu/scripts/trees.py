"""Builds the source trees with the merge function of the fork's own triage/run.py, and checks them against trees.json.

    trees.py             merges and checks out every tree of trees.json
    trees.py versions    writes src/vllm_router/_version.py into every tree (git ignores that file)
"""
import json
import os
import pathlib
import sys

PS = pathlib.Path(os.environ.get("PS", "/content/ps"))
WANT = json.loads((pathlib.Path(__file__).resolve().parent / "trees.json").read_text())

if sys.argv[1:] == ["versions"]:
    for name, t in WANT["trees"].items():
        target = PS / "trees" / name / "src/vllm_router/_version.py"
        target.write_text(f'__version__ = "{name}+{t["tree"][:12]}"\n__version_tuple__ = (0, 0, __version__)\n')
        print(target, target.read_text().split("\n")[0])
    sys.exit()

os.environ["RUNNER_TEMP"] = str(PS)  # run.py then works in $PS/stack
sys.path.insert(0, str(PS / "fork/triage"))
import run  # noqa: E402

heads = WANT["heads"]
run.git("fetch", "--quiet", "origin", *sorted(set(heads.values())))
for name, t in WANT["trees"].items():
    commit, problem = run.merge(WANT["main"], [[n, heads[str(n)]] for n in t["merged"]], t["patches"])
    assert not problem, (name, problem)
    tree = run.git("rev-parse", commit + "^{tree}")
    print(f"{name}: {len(t['merged'])} pull requests, tree {tree}", "as expected" if tree == t["tree"] else f"NOT {t['tree']}")
    assert tree == t["tree"]
    if not (PS / "trees" / name).exists():
        run.git("worktree", "add", "--quiet", "--detach", str(PS / "trees" / name), commit)
