# Rewind Evolution

Evolves small teams of AIs that fix broken programs, and replays the same evolution with different luck.

**[Read the paper: Evolution Plays Dice](PAPER.md)** ([PDF](paper.pdf), [Zenodo](https://doi.org/10.5281/zenodo.25750353)). It starts with a simple version. **[See the results.](results/README.md)** [The plan](players/RESEARCH-PLAN.md) was written before the first one, and every later change has a date.

By Danish and Aarav.

To cite it: Danish and Aarav (2026). *Evolution Plays Dice: does the same AI team win every time?* Zenodo. https://doi.org/10.5281/zenodo.25750353

## Check the code

You need Python 3.11 or newer and nothing else:

```
python players/run.py --test
python players/evolve.py --test
python players/replay.py --test
python players/report.py --test
```

To ask the AI for new answers, install [Ollama](https://ollama.com) and get `qwen2.5-coder:3b`.

## Repeat the study

You don't need an AI for this: every answer it gave is in `results/`. On a free GitHub computer all replays took about 10 minutes. On Windows it can take hours.

```
mkdir -p players/runs
cp results/bank.jsonl players/runs/
python players/replay.py --offline --children 20 --replays 1-100 --worlds junk clean luck-junk luck-clean --out players/runs/replays.json
python players/replay.py --offline --children 20 --replays 1-10 --rewind 5 10 20 --out players/runs/rewinds.json
python players/replay.py --offline --final 5 --out players/runs/replays.json
python players/report.py
```

The [20 secret bugs](https://github.com/aarav17022012-prog/secret-bugs) have their own answers in `results/bank-secret.jsonl`. `.github/workflows/secret.yml` shows how they were played.

## What's inside

- `PAPER.md`, `paper.pdf` and `figures/`: the paper
- `results/`: all results, the report and every answer of the AI
- `bugs/`: 30 small broken Python programs with their fixes and checks
- `players/genes.json`: the steps that evolution can use
- `players/cards.json`: teams designed by hand
- `players/evolve.py`: one evolution
- `players/replay.py`: the replays, and the bank that saves every answer of the AI
- `players/report.py`: turns results into a report with charts
- `.github/workflows/`: runs everything on GitHub's computers

The programs that the AI writes run on your computer, and the sandbox is not a security wall.
