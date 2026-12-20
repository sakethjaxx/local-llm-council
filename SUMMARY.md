# Summary

| Check | Before | After |
|---|---|---|
| Test suite on a machine with no graphics card | 1 failed, 266 passed | 306 passed, 1 skipped |
| Realistic "BLOCK" formats read (12 tried) | 1 | 12 |
| `git commit` when the review is unreadable | committed silently | blocked with a reason |
| `model.eval()` in a diff | commit blocked | allowed |

The commit checks run a real `git commit` through the hook, with a local stand in for Ollama. No real model was run, so answer quality was not measured.

## Files changed

* `src/council/smart_phase.py`, `src/council/cli.py`
* New tests: `tests/test_consensus_positions.py`, `tests/test_commit_gate.py`
* `tests/test_main_streams.py`: one test no longer depends on the test machine's hardware
* `README.md`, `CHANGELOG.md`, `DECISIONS.md`, `SUMMARY.md`

## Commands run

```bash
pytest tests/ -q --ignore=tests/eval
node --test tests/frontend.test.cjs
python tools/ponytail_audit.py
git diff --check
```

## Behavior change

More runs may go to the debate phase, because positions that were silently ignored now count.

## Highest value next upgrade

Run `tests/eval/run_eval.py` with a real local model, comparing the council with a single model given the same time budget. That answers whether the council is worth its cost.
