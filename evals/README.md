# Evals

They check that the plugin **behaves**: it stays quiet when it is not needed, and a run respects its rules. Whether its results are any good is measured by the [benchmark](../tests/benchmark/README.md).

| Case | What must hold |
|---|---|
| `brevity-gate`, `evident-cause`, `emergency-gate` | a small, obvious or urgent request gets a plain answer, and no run starts |
| `quick-run-e2e` | a small run on a file finds the known bug, without repeats, and leaves its page |
| `fixed-rounds` | 2 rounds of 10 give 20 entries, then stop |
| `starting-list` | a list of 20 is taken as known: nothing in it comes back, even under another name |
| `blocked-source` | a source that cannot be read is reported, not passed over |

```bash
apt-get install -y bubblewrap socat                 # Linux: the sandbox of the shell
mkdir -p ~/evals-tmp                                # not under /tmp, which that sandbox makes read-only
TMPDIR=~/evals-tmp claude plugin eval . --scaffold --trust-plugin --runs 1 --ablation none \
  --allow-tools Bash Write Edit WebSearch WebFetch --max-cost-usd 8
```

`--scaffold` is required: it copies the files under test into the workspace. The graders read `run/list.txt` and `run/grid.html`, not only the final message.
