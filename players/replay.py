"""Rewinds evolution: the same start many times, with only the luck changed.

    python players/replay.py --replays 1-20 --children 40 --bank bank.jsonl --out replays.json
    python players/replay.py ... --rewind 5 10 15 --branches 10     also rewinds each replay to its middle
    python players/replay.py --final 5 --out replays.json     plays its 5 most common winners 600 more times each
    python players/replay.py --final 5 --tries 3 ...           only the 3rd of the 20 tries, to share the work between computers
    python players/replay.py --final 5 --bugs FOLDER ...       plays other bugs instead, such as the secret ones
    python players/replay.py ... --offline      uses only saved answers, so anyone can repeat it without an AI
    python players/replay.py --merge a.jsonl b.jsonl --bank bank.jsonl
    python players/replay.py --test             checks this file, without an AI

Every replay starts from one plain AI. In the "junk" world a team may have useless steps, in the "clean" world
it may not. All other rules are the same. "luck-junk" and "luck-clean" have the same changes but no selection:
every child lives and the winner is picked blindly. Without them we can't tell evolution repeating itself from chance.

The bank saves every answer of the AI. Even with the same seed the AI doesn't always write the same thing, so
only saved answers make a rewind exact. Each question has up to POOL answers, and each replay draws its own
TRIES of them for every bug, so replays share work without all having the same luck.
"""
import argparse, collections, hashlib, itertools, json, pathlib, random, time
import evolve, run

POOL = 8
START = {"One AI": ["fix"]}
WORLDS = ("junk", "clean", "luck-junk", "luck-clean")
FINAL = 20  # new answers for each bug in the final test


class Stopped(Exception):
    """No saved answer, and we may not ask the AI (any more)."""


class Bank:
    def __init__(self, path, ai=None, until=float("inf")):
        self.path, self.ai, self.until, self.new, self.used = path, ai, until, 0, set()
        self.saved = read_bank(path) if path.exists() else {}

    def ask(self, prompt, seed, limit=2000):
        key = hashlib.sha256(f"{run.MODEL}|{seed}|{limit}|{prompt}".encode()).hexdigest()[:24]
        if key not in self.saved:
            if not self.ai or time.time() > self.until:
                raise Stopped
            self.saved[key] = list(self.ai(prompt, seed, limit))
            with open(self.path, "a", encoding="utf-8") as file:
                file.write(json.dumps([key, *self.saved[key]]) + "\n")
            self.new += 1
        self.used.add(key)
        return tuple(self.saved[key])


def read_bank(path):
    saved = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            key, reply, tokens = json.loads(line)
        except ValueError:
            continue  # a line cut off when a computer was stopped; its question is just asked again
        saved.setdefault(key, [reply, tokens])  # the first answer stays, or old replays would change
    return saved


def remember(work):
    """Running the same program on the same inputs again gives the same result, so do it once."""
    known = {}
    def remembered(*args, **more):
        key = repr((args, more))
        if key not in known:
            known[key] = work(*args, **more)
        return known[key]
    return remembered


def luck(world, number, children, library):
    """No selection and no AI: random parents, every child lives, and a random team dies when there are too many."""
    dice, living, born = random.Random(f"{world} {number}"), [START["One AI"]], [START["One AI"]]
    for _ in range(children):
        genes, _ = evolve.child_of(dice.choice(living), dice.choice(living), library, dice, world == "luck-junk", born)
        if genes:
            born.append(genes)
            living.append(genes)
            if len(living) > 2 * evolve.LIVING:
                living.pop(dice.randrange(len(living)))
    winner = dice.choice(living)
    return {"world": world, "replay": number, "from": 0, "branch": 0, "winner": winner, "design": evolve.useful(winner, library)}


def score(genes, bugs, library, ask, mark, seeds):
    rows = []
    for bug in bugs:
        for seed in seeds(bug):
            done = run.play([library[g]["step"] for g in genes], evolve.seen_by_player(bug), seed, ask)
            rows.append((bool(mark(bug, done["code"])), done["tokens"]))
    return rows


def replay(world, number, children, bugs, library, ask, mark, start=0, branch=0):
    """One evolution, or with start, a new future for replay `number` after its first `start` children.
    Every future gets the same number of new children, or late rewinds would agree only for lack of time.
    The winner is scored again on answers that were never used to choose it."""
    def new_luck(name):
        dice = random.Random(name)
        return dice, {bug["id"]: dice.sample(range(1, POOL + 1), POOL) for bug in bugs}
    dice, draws = new_luck(f"replay {number}")
    first, rewind = draws, None
    if start:
        later, draws = new_luck(f"replay {number} from {start} branch {branch}")
        rewind = (start, later, lambda bug: draws[bug["id"]][:evolve.TRIES])
    family, _, _ = evolve.evolve(list(bugs), library, 1e9, dice, ask, mark, log=lambda *_: None, most=start + children + 1,
                                 starters=START, junk=world == "junk", drift=True, seeds=lambda bug: first[bug["id"]][:evolve.TRIES], rewind=rewind)
    winner = max((m for m in family if m["alive"]), key=lambda m: m["score"])
    rows, base = (score(m["genes"], bugs, library, ask, mark, lambda bug: draws[bug["id"]][evolve.TRIES:]) for m in (winner, family[0]))
    each = POOL - evolve.TRIES
    by_bug = {bug["id"]: [sum(r[0] for r in part[i * each:(i + 1) * each]) for part in (rows, base)] for i, bug in enumerate(bugs)}
    return {"world": world, "replay": number, "from": start, "branch": branch, "winner": winner["genes"], "design": evolve.useful(winner["genes"], library),
            "score": winner["score"], "fresh_score": round(evolve.closeness(rows, base), 3),
            "fresh_fixed": sum(r[0] for r in rows), "one_ai_fixed": sum(r[0] for r in base), "fresh_tries": len(rows),
            "fresh_by_bug": by_bug, "family": family}  # for each bug, how often the winner fixed it, and One AI


def final_test(done, top, tries, bugs, library, ask, mark):
    """One AI and the most common winners, on answers no replay has seen. Gives what each fixed, and who isn't finished."""
    winners = collections.Counter(tuple(d["design"]) for d in done if "score" in d and not d["from"])
    results, base = [], None
    teams = [("fix",)] + [g for g, _ in winners.most_common(top) if g != ("fix",)]
    for genes in teams:
        try:
            rows = score(genes, bugs, library, ask, mark, lambda bug: [POOL + n for n in tries])
        except Stopped:
            break
        base = base or rows
        results.append({"design": genes, "wins": winners[genes], "fixed": sum(r[0] for r in rows), "tries": len(rows), "tokens": sum(r[1] for r in rows),
                        "score": round(evolve.closeness(rows, base), 3), "rows": [[bug["id"], n, *row] for (bug, n), row in zip(itertools.product(bugs, tries), rows)]})
    return results, teams[len(results):]


def agree(designs):
    """How often two of them are the same, in percent."""
    pairs = list(itertools.combinations(designs, 2))
    return 100 * sum(a == b for a, b in pairs) / len(pairs) if pairs else None


def summary(done):
    for world in WORLDS:
        mine = [d for d in done if d["world"] == world and not d["from"]]
        if not mine:
            continue
        designs = collections.Counter(" > ".join(d["design"]) for d in mine)
        print(f"\n{world}: {len(mine)} replays, {len(designs)} different winners"
              + (f", average fresh score {sum(d['fresh_score'] for d in mine) / len(mine):.3f}" if "fresh_score" in mine[0] else ""))
        if len(mine) > 1:
            print(f"  two replays end with the same design {agree([d['design'] for d in mine]):.0f}% of the time")
        for design, n in designs.most_common(5):
            print(f"  {n}x {design}")
        for start in sorted({d["from"] for d in done if d["world"] == world} - {0}):
            futures = collections.defaultdict(list)
            for d in done:
                if d["world"] == world and d["from"] == start:
                    futures[d["replay"]].append(d["design"])
            rates = [agree(f) for f in futures.values() if len(f) > 1]
            if rates:
                print(f"  rewound to child {start}: two futures of the same past end the same {sum(rates) / len(rates):.0f}% of the time ({len(rates)} pasts)")


def test():
    import tempfile
    run.run = remember(run.run)
    library = json.loads((evolve.HERE / "genes.json").read_text(encoding="utf-8"))
    assert evolve.useful("spy fix check dream again".split(), library) == ["fix", "check", "again"]
    bugs = [{"id": f"b-{i}", "should": f"rule {i}", "function": "f", "code": "broken", "checks": [{"args": [], "expect": 1}]} for i in range(12)]
    asked = []
    def moody(prompt, seed, limit=0):  # like the real AI, it never answers the same way twice
        asked.append(prompt)
        good = random.Random(f"{prompt}{seed}{len(asked)}").random() < (.9 if "Compare every word" in prompt else .4)
        return "good" if good else "bad", 100
    mark = lambda bug, code: code == "good\n"
    with tempfile.TemporaryDirectory() as folder:
        path = pathlib.Path(folder) / "bank.jsonl"
        bank = Bank(path, moody)
        play = lambda bank, world, n: replay(world, n, 12, bugs, library, bank.ask, mark)
        first = [play(bank, w, n) for w in ("junk", "clean") for n in (1, 2)]
        # Rewound from the file alone, every birth and death is the same.
        assert [play(Bank(path), w, n) for w in ("junk", "clean") for n in (1, 2)] == first
        assert first[0]["family"] != first[1]["family"]
        assert all([sum(v) for v in zip(*d["fresh_by_bug"].values())] == [d["fresh_fixed"], d["one_ai_fixed"]] and len(d["fresh_by_bug"]) == 12 for d in first)
        # A middle rewind keeps the past and changes the future, and it can be repeated exactly too.
        rewound = lambda bank, b: replay("clean", 1, 12, bugs, library, bank.ask, mark, 5, b)
        futures = [rewound(bank, b) for b in range(1, 5)]
        assert [rewound(Bank(path), b) for b in range(1, 5)] == futures
        past = lambda d: [m["genes"] for m in d["family"][:6]]
        assert all(past(f) == past(first[2]) for f in futures)
        assert max(len(f["family"]) for f in futures) == 18
        assert len({str([m["genes"] for m in f["family"]]) for f in futures}) > 1
        assert all(evolve.useful(m["genes"], library) == m["genes"] for d in first[2:] for m in d["family"])
        blind = [luck("luck-clean", n, 20, library) for n in range(30)]
        assert blind == [luck("luck-clean", n, 20, library) for n in range(30)] and agree([d["design"] for d in blind]) < 30
        # The final test, shared between computers and put together, is the same as on one computer.
        ended = [{"design": d.split(), "score": 1, "from": start} for d, n, start in (("fix check retry", 3, 0), ("fix-by-rules", 2, 0), ("fix", 1, 0), ("rewrite", 9, 5)) for _ in range(n)]
        parts = [Bank(pathlib.Path(folder) / f"{n}.jsonl", moody) for n in (1, 2, 3)]
        for n, part in enumerate(parts, 1):
            assert final_test(ended, 2, [n], bugs, library, part.ask, mark)[1] == []
        assert not set(bank.saved) & set(parts[0].saved) and not set(parts[0].saved) & set(parts[1].saved)
        whole = Bank(pathlib.Path(folder) / "whole.jsonl")
        whole.saved = {k: v for part in parts for k, v in part.saved.items()}
        results, missing = final_test(ended, 2, [1, 2, 3], bugs, library, whole.ask, mark)
        assert not missing and [(r["design"], r["wins"], r["tries"]) for r in results] == [(("fix",), 1, 36), (("fix", "check", "retry"), 3, 36), (("fix-by-rules",), 2, 36)]
        assert all(sum(row[2] for row in r["rows"]) == r["fixed"] for r in results) and results[0]["score"] == .8 and results[2]["fixed"] > results[0]["fixed"]
        assert final_test(ended, 2, [1, 4], bugs, library, whole.ask, mark) == ([], [r["design"] for r in results])  # try 4 is missing, and we say so
        assert agree(["a", "a", "b"]) == 100 / 3 and agree(["a"]) is None
        # A stopped run picks up where it was, and a line cut in half does no harm.
        text = path.read_text(encoding="utf-8")
        path.write_text(text[:len(text) // 2], encoding="utf-8")
        before = len(asked)
        try:
            play(Bank(path), "clean", 2)
            raise AssertionError("it should have stopped")
        except Stopped:
            pass
        play(Bank(path, moody), "clean", 2)
        assert 0 < len(asked) - before < bank.new
        path.write_text('["k", "old", 1]\n["k", "new", 2]\n', encoding="utf-8")
        assert read_bank(path) == {"k": ["old", 1]}
    print("ok")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--worlds", nargs="+", choices=WORLDS, default=["junk", "clean"])
    p.add_argument("--replays", default="1-20")
    p.add_argument("--children", type=int, default=40)
    p.add_argument("--rewind", nargs="+", type=int, default=[], help="also rewind to these children")
    p.add_argument("--branches", type=int, default=10, help="new futures for each middle rewind")
    p.add_argument("--final", type=int, default=0, help="only play this many of the most common winners in --out again")
    p.add_argument("--bugs", type=pathlib.Path, help="with --final: play the bugs in this folder instead, such as the secret ones")
    p.add_argument("--tries", default=f"1-{FINAL}", help="which tries of the final test")
    p.add_argument("--model", default=run.MODEL)
    p.add_argument("--minutes", type=float, default=1e9)
    p.add_argument("--bank", type=pathlib.Path, default=evolve.HERE / "runs" / "bank.jsonl")
    p.add_argument("--out", type=pathlib.Path, default=evolve.HERE / "runs" / "replays.json")
    p.add_argument("--offline", action="store_true")
    p.add_argument("--merge", nargs="+", type=pathlib.Path)
    p.add_argument("--test", action="store_true")
    a = p.parse_args()
    if a.test:
        return test()
    a.bank.parent.mkdir(exist_ok=True)
    a.out.parent.mkdir(exist_ok=True)
    if a.merge:
        saved = read_bank(a.bank) if a.bank.exists() else {}
        for path in a.merge:
            for key, answer in read_bank(path).items():
                saved.setdefault(key, answer)
        a.bank.write_text("".join(json.dumps([k, *v]) + "\n" for k, v in saved.items()), encoding="utf-8")
        return print(len(saved), "answers in the bank")
    library = json.loads((evolve.HERE / "genes.json").read_text(encoding="utf-8"))
    run.MODEL = a.model
    bank = Bank(a.bank, None if a.offline else run.ask, time.time() + a.minutes * 60)
    run.run, mark = remember(run.run), remember(evolve.fixed)
    span = lambda text: range(int(text.split("-")[0]), int(text.split("-")[-1]) + 1)
    if a.final:
        results, missing = final_test(json.loads(a.out.read_text(encoding="utf-8")), a.final, span(a.tries), evolve.load_bugs(a.bugs), library, bank.ask, mark)
        a.out.with_name("secret.json" if a.bugs else "final.json").write_text(json.dumps(results), encoding="utf-8")
        for r in results:
            print(f"{' > '.join(r['design'])}: {r['fixed']}/{r['tries']} fixed, {r['tokens']} tokens, score {r['score']}, won {r['wins']} replays")
        if missing:
            raise SystemExit(f"Not finished, answers are missing for: {', '.join(' > '.join(g) for g in missing)}")
        return
    done, waiting = [], 0
    for number in span(a.replays):
        for world in a.worlds:
            if world.startswith("luck"):
                done.append(luck(world, number, a.children, library))
                continue
            for start, branch in [(0, 0)] + [(s, b) for s in a.rewind for b in range(1, a.branches + 1)]:
                try:
                    done.append(replay(world, number, a.children, evolve.load_bugs(), library, bank.ask, mark, start, branch))
                    print(f"{world} {number}" + (f" from child {start}, future {branch}" if start else "")
                          + f": {' > '.join(done[-1]['winner'])}, {bank.new} new answers so far", flush=True)
                except Stopped:
                    waiting += 1
    a.out.write_text(json.dumps(done, indent=1), encoding="utf-8")
    summary(done)
    print(f"\n{len(done)} replays finished, {waiting} still need answers from the AI")


if __name__ == "__main__":
    main()
