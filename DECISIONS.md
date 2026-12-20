# Decision: fix the two gates LLM Council is trusted for

1. **Consensus gate:** 11 of 12 realistic ways a model writes "BLOCK" were not read, including the backticks used in the project's own prompt, so a dissent could be skipped.
2. **Commit gate:** when the review failed to produce a verdict, the commit passed as if it had been approved.
3. **False alarms:** `model.eval()` blocked commits, which makes a hook unusable in any PyTorch repository.
4. **Why not a new feature:** the README promises dissenters are never silenced, so the promise has to hold first.
5. **Profile value:** failing safely on unreliable model output is core work for production language model systems.
