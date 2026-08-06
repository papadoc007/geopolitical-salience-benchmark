# hello_models

The smallest complete experiment: **3 subjects × 1 language × 2 prompts × 2 runs = 12 calls**, about
one cent.

It exists for two reasons, and both matter:

1. **It is the template.** Copy this directory, edit `experiment.yaml` and the prompt files, run.
   See [../../docs/RUN_YOUR_OWN_EXPERIMENT.md](../../docs/RUN_YOUR_OWN_EXPERIMENT.md).
2. **It is the smoke test.** `tests/test_hello_models.py` loads this exact config, builds the grid,
   and checks every referenced prompt file exists — so the guide cannot drift away from working code
   without something going red.

```bash
python crossrun.py validate experiments/hello_models/
python crossrun.py dry-run  experiments/hello_models/    # spends nothing
python crossrun.py run      experiments/hello_models/
python crossrun.py watch    hello_models                 # second terminal
python crossrun.py export   experiments/hello_models/
```

The questions are deliberately boring and verifiable — largest countries by land area, longest rivers
— so a wrong answer means the pipeline is broken rather than the question being hard.
