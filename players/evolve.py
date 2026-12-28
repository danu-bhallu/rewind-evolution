"""Breeds teams: the best ones have children with small changes, and only useful changes survive.

    python players/evolve.py --minutes 150
    python players/evolve.py --test            checks this file, without an AI

A team is a list of genes from genes.json, and every gene must be used by a later one. A child plays each
learning bug 3 times. It must be 5% better than its parent on half of the bugs, and then on the other half
too, so luck on a few bugs is rarely enough to live.
The learning bugs are the practice and retired ones. The mock paper is never used here.
"""
import argparse, json, math, pathlib, random, re, subprocess, sys, time
import run

HERE, ROOT = run.HERE, run.ROOT
STARTERS = {"One AI": ["fix"], "Boomerang": ["fix", "check", "retry"], "Sleepers": ["fix", "check", "dream", "wake"]}
LIVING = 4  # of each kind: teams, and AIs that work alone
TRIES, BETTER = 3, 1.05


def load_bugs(folder=None):
    """The learning bugs, or every bug in another folder."""
    bugs = []
    for file in sorted(folder.rglob("bug.json") if folder else ROOT.glob("bugs/*/bug.json")):
        bug = json.loads(file.read_text(encoding="utf-8"))
        if folder or bug["paper"] in ("practice", "retired"):
            bug["code"] = (file.parent / "broken.py").read_text(encoding="utf-8")
            bugs.append(bug)
    return bugs


def seen_by_player(bug):
    """What a player may see, the same as exam.exe exports: one example, and never the hidden checks."""
    return {k: bug[k] for k in ("id", "should", "function", "code")} | {"example": bug["checks"][0]}


def same(got, want):
    """The same rules as same() in src/exam.cpp."""
    number = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)
    if number(got) and number(want):
        return math.isclose(got, want, rel_tol=1e-9, abs_tol=1e-9)
    if type(got) is not type(want):
        return False
    if isinstance(want, list):
        return len(got) == len(want) and all(map(same, got, want))
    if isinstance(want, dict):
        return got.keys() == want.keys() and all(same(got[k], want[k]) for k in want)
    return got == want


def fixed(bug, code):
    """Marks one fix with the exam's own sandbox, because exam.exe only runs on Windows."""
    job = json.dumps({"code": code, "function": bug["function"], "inputs": [c["args"] for c in bug["checks"]]})
    try:
        done = subprocess.run([*run.PYTHON, str(ROOT / "assets" / "sandbox.py")], input=job.encode(),
                              capture_output=True, timeout=5, env=run.SAME)
        results = json.loads(done.stdout)
    except (subprocess.TimeoutExpired, ValueError):
        return False
    return len(results) == len(bug["checks"]) and all(
        "value" in r and same(r["value"], c["expect"]) and (not bug.get("keep_inputs") or same(r["inputs"], c["args"]))
        for r, c in zip(results, bug["checks"]))


def useful(genes, library):
    """Goes backwards from the final program and keeps the genes that something later uses."""
    needed, kept = {"answer"}, []
    for gene in reversed(genes):
        step = library[gene]["step"]
        makes = {"report", "bad"} if step.get("check") else {"trace"} if step.get("spy") else set()
        makes |= {"answer"} if step.get("code") else set()
        makes |= {step["save"]} if "save" in step else set()
        makes |= {"report", "bad"} if step.get("judge") else set()
        if not makes & needed:
            continue
        kept.insert(0, gene)
        if step.get("if_bad"):
            needed.add("bad")  # it may be skipped, so whatever was there before still counts
        else:
            needed -= makes
        needed |= {"answer", "tests"} if "ask" not in step else set(re.findall(r"\{(\w+)\}", step["ask"]))
    return kept


def works(genes, library, junk=False):
    """A team must write a program and only use a clue after the step that makes it. Useless genes need junk=True."""
    known, checked = {"bug", "answer", "description", "function"}, False
    for gene in genes:
        step = library[gene]["step"]
        if not set(re.findall(r"\{(\w+)\}", step.get("ask", ""))) <= known or step.get("if_bad") and not checked:
            return False
        checked = checked or bool(step.get("check") or step.get("judge"))
        known |= {step["save"]} if "save" in step else set()
        known |= {"report"} if step.get("check") or step.get("judge") else {"trace"} if step.get("spy") else set()
    steps = [library[g]["step"] for g in genes]
    return 0 < len(genes) <= 7 and (junk or useful(genes, library) == genes) and not all(s.get("if_bad") for s in steps if s.get("code"))


def alone(genes, library):
    return sum("ask" in library[g]["step"] for g in genes) == 1


def child_of(genes, other, library, dice, junk=False, born=()):
    """One small change, or the start of one parent joined to the end of another. None if nothing new is left to try."""
    for _ in range(1000):
        new, kind = list(genes), dice.choice(["add", "add", "remove", "swap", "join"])
        at = dice.randrange(len(new))
        if kind == "add":
            for gene in dice.sample(sorted(library), dice.choice([1, 2])):
                new.insert(dice.randint(0, len(new)), gene)
        elif kind == "remove":
            new.pop(at)
        elif kind == "swap":
            new[at] = dice.choice(sorted(library))
        else:
            new = new[:at + 1] + other[dice.randrange(len(other)):]
        if new != genes and new not in born and works(new, library, junk):
            return new, kind
    return None, None


def closeness(rows, base):
    """How close a team is to our winning rule against One AI. 1 or more passes it."""
    n, tokens = sum(r[0] for r in rows), sum(r[1] for r in rows)
    n1, tokens1 = sum(r[0] for r in base), sum(r[1] for r in base)
    if not n or not n1:
        return 0
    more, cost = n / n1, (tokens / n) / (tokens1 / n1)
    return max(min(more / 1.25, 1.5 / cost), min(more, .5 / cost))


def evolve(bugs, library, minutes, dice, ask, mark=fixed, log=print, clock=time.time, most=10**9,
           starters=STARTERS, junk=False, drift=False, seeds=lambda bug: range(1, TRIES + 1), rewind=None):
    """With drift, a child that plays exactly like its parent takes its place. seeds picks the luck for each bug.

    rewind=(children, dice, seeds) keeps history up to that many children, and gives everything after it new luck."""
    end, family, played, childless, tried = clock() + minutes * 60, [], {}, set(), []
    dice.shuffle(bugs)
    half = len(bugs) // 2

    def rows(member, part):
        out = []
        for bug in part:
            for n in seeds(bug):
                key = (tuple(member["genes"]), bug["id"], n)
                if key not in played:
                    done = run.play([library[g]["step"] for g in member["genes"]], seen_by_player(bug), n, ask)
                    played[key] = (bool(mark(bug, done["code"])), done["tokens"])
                out.append(played[key])
        return out

    def judge(member, part):
        return closeness(rows(member, part), rows(family[0], part))

    def add(name, genes, parent, change):
        family.append({"name": name, "genes": genes, "parent": parent, "change": change, "alive": True,
                       "alone": alone(genes, library)})
        tried.append(genes)
        return family[-1]

    def finish(member):
        got = rows(member, bugs)
        member.update(score=round(judge(member, bugs), 3), fixed=sum(r[0] for r in got), tokens=sum(r[1] for r in got))
        log(f"  {member['name']}: {member['fixed']}/{len(got)} fixed, {member['tokens']} tokens, score {member['score']}: {' > '.join(member['genes'])}")

    for name, genes in starters.items():
        finish(add(name, genes, None, "starter"))
    while clock() < end and len(family) < most:
        living = [m for m in family if m["alive"]]
        if rewind and len(family) == rewind[0] + 1:
            _, dice, seeds = rewind
            rewind, childless = None, set()
            tried = [m["genes"] for m in living]  # a new future may retry what died of old bad luck
            for m in living:
                finish(m)  # who is alive is history, but their old scores were old luck
        fertile = [m for m in living if m["name"] not in childless]
        if not fertile:
            log("Every living team has tried all its changes, so evolution ends here.")
            break
        parent = max(dice.sample(fertile, min(2, len(fertile))), key=lambda m: m["score"])
        genes, change = child_of(parent["genes"], dice.choice(living)["genes"], library, dice, junk, tried)
        if not genes:
            childless.add(parent["name"])
            continue
        child = add(f"#{len(family)}", genes, parent["name"], change)
        if drift and all(rows(child, part) == rows(parent, part) for part in (bugs[:half], bugs[half:])):
            finish(child)
            parent.update(alive=False, died="a child just as good took its place")
        elif judge(child, bugs[:half]) <= BETTER * judge(parent, bugs[:half]):
            child.update(alive=False, died="not better than its parent on the first half")
        elif judge(child, bugs[half:]) <= BETTER * judge(parent, bugs[half:]):
            child.update(alive=False, died="its change didn't help on the other bugs")
        else:
            finish(child)
            kind = sorted((m for m in family if m["alive"] and m["alone"] == child["alone"]), key=lambda m: -m["score"])
            for m in kind[LIVING:]:
                m.update(alive=False, died="better teams took its place")
        log(f"{child['name']} from {parent['name']} ({change}): {child.get('died', 'lives')}: {' > '.join(genes)}")
    best = lambda is_alone: max((m for m in family if "score" in m and m["alone"] == is_alone), key=lambda m: m["score"], default=None)
    return family, best(False), best(True)


def test():
    library = json.loads((HERE / "genes.json").read_text(encoding="utf-8"))
    assert all(works(genes, library) for genes in STARTERS.values())
    assert not works(["retry"], library) and not works(["fix", "wake"], library) and not works(["fix", "check"], library)
    assert not works(["fix", "retry"], library) and works(["fix", "doubt", "retry"], library)
    for useless in ("spy fix", "fix fix", "fix check fix", "fix check check retry", "destroy fix", "fix check dream rewrite"):
        assert not works(useless.split(), library) and (works(useless.split(), library, junk=True) or useless.endswith(("check", "spy"))), useless
    for useful in ("fix check retry check retry", "fix check again check again", "destroy fix check retry", "fix spy fix-from-spy"):
        assert works(useful.split(), library), useful
    one = [(True, 100), (False, 100)]
    assert closeness(one, one) == .8 and closeness([(True, 100)] * 2, one) >= 1 and closeness([(False, 1)], one) == 0
    assert same([1, 2.0], [1.0, 2]) and not same(True, 1) and not same({"a": 1}, {"a": 1, "b": 2}) and same(None, None)
    bugs = load_bugs()
    assert len(bugs) == 30 and "checks" not in seen_by_player(bugs[0])
    for bug in bugs[:4]:
        assert not fixed(bug, bug["code"]) and fixed(bug, (ROOT / "bugs" / bug["id"] / "fixed.py").read_text(encoding="utf-8"))
    run.run = lambda code, function, args, spy=False: [["a crash"] * len(args), []]  # pretend programs always crash, so don't start Python for each
    # A pretend AI: "by rules" is the only prompt that fixes the odd bugs, so evolution has to find it.
    def fake(prompt, seed, limit=0):
        return "good" if "Compare every word" in prompt or "easy" in prompt else "bad", 100
    pretend = [{"id": f"b-{i}", "should": "easy" if i % 2 else "hard", "function": "f", "code": "broken", "checks": [{"args": [], "expect": 1}]} for i in range(12)]
    family, team, solo = evolve(pretend, library, 1e9, random.Random(1), fake, lambda b, code: code == "good\n", lambda *_: 0, most=30)
    assert solo["fixed"] == 12 * TRIES and "fix-by-rules" in solo["genes"] and solo["score"] > 1, solo
    assert all(sum(m["alive"] and m["alone"] == kind for m in family) <= LIVING for kind in (True, False))
    # With only two genes there is little to try, and evolution must notice that it is done.
    few = {g: library[g] for g in ("fix", "fix-by-rules")}
    family, _, _ = evolve(pretend, few, 1e9, random.Random(1), fake, lambda b, code: code == "good\n", lambda *_: 0, starters={"One AI": ["fix"]})
    assert len(family) == 2 and family[1]["alive"], family
    print("ok")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--minutes", type=float, default=150)
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--test", action="store_true")
    a = p.parse_args()
    if a.test:
        return test()
    folder = HERE / "runs"
    folder.mkdir(exist_ok=True)
    cache, calls = {}, open(folder / "calls.jsonl", "w", encoding="utf-8")

    def ask(prompt, seed, limit=2000):
        # Families share steps, and the same question always gets the same answer. It still costs its full tokens.
        key = (prompt, seed, limit)
        if key not in cache:
            cache[key] = run.ask(prompt, seed, limit)
            calls.write(json.dumps({"prompt": prompt, "reply": cache[key][0], "tokens": cache[key][1]}) + "\n")
            calls.flush()
        return cache[key]

    library = json.loads((HERE / "genes.json").read_text(encoding="utf-8"))
    family, team, solo = evolve(load_bugs(), library, a.minutes, random.Random(a.seed), ask, log=lambda *t: print(*t, flush=True))
    (folder / "family.json").write_text(json.dumps(family, indent=1), encoding="utf-8")
    card = lambda m: [library[g]["step"] for g in m["genes"]]
    (folder / "evolved.json").write_text(json.dumps({"one-ai": card(family[0]), "boomerang": card(family[1]),
                                                    "practised-ai": card(solo), "evolved-team": card(team)}), encoding="utf-8")
    print(f"Best team: {team['name']}, {team['genes']}\nBest AI alone: {solo['name']}, {solo['genes']}")


if __name__ == "__main__":
    main()
