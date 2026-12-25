# Checks for the open pull requests of vLLM's production-stack

This branch of a fork runs the project's own checks on open pull requests of [vllm-project/production-stack](https://github.com/vllm-project/production-stack), each merged into today's `main`. Many of them have had no test run on their last commit, because runs from outside contributors wait for an approval.

**The results are in [RESULTS.md](RESULTS.md), and [QUEUE.md](QUEUE.md) sorts all open pull requests.**

- `triage/selection.txt` names what to check. A push that changes it starts a run.
- `triage/run.py` merges, runs the checks and says what they found. If a pull request brings tests, their files also run without its change, to see that they fail.
- `.github/workflows/triage.yml` has no secrets, a read-only token and no shared cache. Nothing is pushed to the project.

| Check | What it runs |
|---|---|
| lint | `ruff check src` and all pre-commit hooks |
| python | the Python tests, installed without vLLM, LMCache and CUDA. On `main` that gives the same tests as the full installation |
| full | `uv sync --all-extras --all-groups` and `uv run pytest`, as in the project's `ci.yml` |
| router | the router in front of the project's four fake engines, 60 seconds of load |
| helm | `helm lint`, the chart's unit tests, and whether `values.schema.json` matches `values.yaml` |
| upgrade | installs `main`'s chart with three of the project's example files on a kind cluster, then `helm upgrade` to the merged chart. The pods don't start there; what counts is whether Kubernetes accepts every object |
| operator | the operator's unit tests, compared with `main`, where six of them fail |

What it can't check: anything that needs a GPU, a running engine or a real cluster. [GPU.md](GPU.md) has tests with two real vLLM engines, which ran on a rented machine.

Claude, an AI assistant, wrote these scripts.
