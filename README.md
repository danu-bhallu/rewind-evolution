# Rewind Evolution

Evolves small teams of AIs that fix broken programs, and replays the same evolution with different luck.

*The study started on 27 December 2026. There are no results yet. [The plan](players/RESEARCH-PLAN.md) was written before the first one.*

By Danish and Aarav.

## Check the code

You need Python 3.11 or newer and nothing else:

```
python players/run.py --test
python players/evolve.py --test
python players/replay.py --test
python players/report.py --test
```

To ask the AI for new answers, install [Ollama](https://ollama.com) and get `qwen2.5-coder:3b`.

## What's inside

- `bugs/`: 30 small broken Python programs with their fixes and checks
- `players/genes.json`: the steps that evolution can use
- `players/cards.json`: teams designed by hand
- `players/evolve.py`: one evolution
- `players/replay.py`: the replays, and the bank that saves every answer of the AI
- `players/report.py`: turns results into a report with charts
- `.github/workflows/`: runs everything on GitHub's computers

The programs that the AI writes run on your computer, and the sandbox is not a security wall.
