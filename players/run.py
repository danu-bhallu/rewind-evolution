"""Lets teams of local AIs try a paper, then marks them with exam.exe.

    python players/run.py                      every team, once, on practice
    python players/run.py solo rivals --runs 3
    python players/run.py --play --runs 3      only plays, for computers that can't run exam.exe
    python players/run.py --mark FOLDER        marks the fixes saved by --play
    python players/run.py --test               checks this file, without an AI

A team is a card in cards.json: steps that run in order. {bug} is the question, {answer} the
newest program, and "save" keeps a reply for later steps. The last program is handed in.

Steps that cost no tokens, because they run code instead of asking an AI:
  {"check": true}   tries {answer} on the example and on the tests in {tests}, and writes {report}
  {"spy": true}     runs {answer} on the first test (or the example) and writes each step in {trace}
A step with "if_bad" only happens when the last check found a problem. "limit" caps how much the AI may
write, and "judge" makes a reply that doesn't start with OK count as a problem.
"""
import argparse, ast, io, json, os, pathlib, re, shutil, subprocess, sys, tempfile, time, urllib.error, urllib.request

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
MODEL = "qwen2.5-coder:3b"
# Every computer must see the same result for the same program, so Python may not shuffle its sets.
PYTHON, SAME = [sys.executable, "-s", "-P", "-B"], os.environ | {"PYTHONHASHSEED": "0"}


def ask(prompt, seed, limit=2000):
    body = {"model": MODEL, "prompt": prompt, "stream": False,
            "options": {"temperature": 0.7, "seed": seed, "num_predict": limit}}
    request = urllib.request.Request("http://127.0.0.1:11434/api/generate", json.dumps(body).encode(),
                                     {"Content-Type": "application/json"})
    for tries_left in (2, 1, 0):
        try:
            with urllib.request.urlopen(request, timeout=600) as reply:
                data = json.load(reply)
            break
        except urllib.error.HTTPError as error:
            print(f"the AI server failed ({error.code}): {error.read().decode(errors='replace')[:300]}", file=sys.stderr, flush=True)
            if error.code < 500 or not tries_left:
                raise
            time.sleep(5)  # it restarts a crashed model by itself
        except OSError as error:  # no answer at all, or a cut line
            print(f"the AI server didn't answer: {error}", file=sys.stderr, flush=True)
            if not tries_left:
                raise
            time.sleep(5)
    return data["response"], data["prompt_eval_count"] + data["eval_count"]


def program(reply):
    blocks = re.findall(r"```(?:python)?[ \t]*\n(.*?)```", reply, re.S)
    return (max(blocks, key=len) if blocks else reply.replace("```", "")).strip() + "\n"


def question(bug):
    args = ", ".join(map(repr, bug["example"]["args"]))
    return (f"What it should do: {bug['should']}\nExample: {bug['function']}({args}) should give "
            f"{bug['example']['expect']!r}\nKeep the function name {bug['function']}.\n\nProgram:\n{bug['code']}")


RUNNER = """
import copy, json, random, sys
random.seed(0)
job = json.load(sys.stdin)
args_list = [eval(a) for a in job["args"]]
space, out, lines = {"__name__": "player"}, [], []
def spy(frame, event, arg):
    if frame.f_code.co_filename != "player":
        return None
    if len(lines) < 25:
        if event == "return":
            lines.append(f"line {frame.f_lineno}: returns {arg!r}"[:160])
        elif event == "line":
            lines.append(f"line {frame.f_lineno}: " + ", ".join(f"{k}={v!r}" for k, v in frame.f_locals.items())[:140])
    return spy
real, sys.stdout = sys.stdout, sys.stderr
try:
    exec(compile(job["code"], "player", "exec"), space)
    for args in args_list:
        try:
            if job["spy"]:
                sys.settrace(spy)
            out.append(repr(space[job["function"]](*copy.deepcopy(args))))
        except Exception as e:
            out.append(f"a crash: {type(e).__name__}: {e}")
        finally:
            sys.settrace(None)
except Exception as e:
    out = [f"a crash: {type(e).__name__}: {e}"] * len(args_list)
real.write(json.dumps([out, lines]))
"""


def run(code, function, args, spy=False):
    """What the program gives for each list of inputs. Only for our own experiment: this is not a real sandbox."""
    job = json.dumps({"code": code, "function": function, "args": [repr(a) for a in args], "spy": spy})
    with tempfile.TemporaryDirectory() as empty:
        try:
            done = subprocess.run([*PYTHON, "-c", RUNNER], input=job, capture_output=True, text=True, timeout=5, cwd=empty, env=SAME)
            return json.loads(re.sub(r"0x[0-9a-fA-F]{8,}", "0x0", done.stdout))  # places in memory change every time
        except (subprocess.TimeoutExpired, ValueError):
            return [["nothing, because it never finished"] * len(args), []]


def read_tests(reply, function):
    """Finds lines like  f(1, "a") == 2  in an AI's reply. Anything that isn't plain values is skipped."""
    tests = []
    for line in reply.splitlines():
        found = re.search(rf"\b{re.escape(function)}\(.*==.*", line)
        try:
            node = ast.parse(found[0].strip("` ").split("  #")[0], mode="eval").body if found else None
            if isinstance(node, ast.Compare) and isinstance(node.left, ast.Call) and not node.left.keywords:
                tests.append(([ast.literal_eval(a) for a in node.left.args], ast.literal_eval(node.comparators[0])))
        except (SyntaxError, ValueError):
            pass
    return tests[:6]


def same(a, b):
    try:
        return ast.dump(ast.parse(a)) == ast.dump(ast.parse(b))
    except (SyntaxError, ValueError):
        return a.strip() == b.strip()


def check(bug, code, tests):
    """The problems we can see without spending a token. An empty text means none."""
    problems = []
    if same(code, bug["code"]):
        problems.append("This is still the broken program, unchanged. The mistake is still in it, even though the example may work.")
    tries = [(bug["example"]["args"], bug["example"]["expect"])] + tests
    for (args, expect), got in zip(tries, run(code, bug["function"], [t[0] for t in tries])[0]):
        if got != repr(expect):
            problems.append(f"{bug['function']}({', '.join(map(repr, args))}) gave {got[:200]}, but {expect!r} was expected.")
    return "\n".join(problems)


def play(card, bug, seed, ask=ask):
    known = {"bug": question(bug), "answer": bug["code"], "description": bug["should"], "function": bug["function"]}
    tokens, start, tests, bad, asked = 0, time.time(), [], False, []
    for step in card:
        if step.get("if_bad") and not bad:
            continue
        if step.get("check"):
            known["report"] = check(bug, known["answer"], tests) or "No problem found."
            bad = known["report"] != "No problem found."
            continue
        if step.get("spy"):
            args = tests[0][0] if tests else bug["example"]["args"]
            out, lines = run(known["answer"], bug["function"], [args], spy=True)
            known["trace"] = f"{bug['function']}({', '.join(map(repr, args))}) gave {out[0][:200]}\n" + "\n".join(lines)
            continue
        # One pass over the prompt, so braces inside programs are never mistaken for blanks.
        prompt = re.sub(r"\{(\w+)\}", lambda m: known.get(m[1], m[0]), step["ask"])
        # The same question gets the same luck in every team, so an extra step can't win by changing the dice.
        reply, used = ask(prompt, seed * 100 + asked.count(prompt), **({"limit": step["limit"]} if "limit" in step else {}))
        asked.append(prompt)
        tokens += used
        if step.get("code"):
            reply = known["answer"] = program(reply)
        if "save" in step:
            known[step["save"]] = reply.strip()
        if step.get("judge"):
            known["report"], bad = reply.strip(), not reply.strip().upper().startswith("OK")
        if step.get("save") == "tests":
            tests = read_tests(reply, bug["function"])
    return {"bug": bug["id"], "code": known["answer"], "tokens": tokens, "seconds": round(time.time() - start, 1)}


def exam(*args):
    done = subprocess.run([str(ROOT / "exam.exe"), *map(str, args)], capture_output=True, text=True, cwd=ROOT)
    if done.returncode:
        raise SystemExit(done.stderr or done.stdout)
    return done.stdout


def save(team, run, paper, fixes):
    sent = HERE / "runs" / f"{paper}-{team}-{run}-fixes.json"
    sent.parent.mkdir(exist_ok=True)
    sent.write_text(json.dumps({"player": team if team in ("one-ai", "practised-ai", "evolved-team") else "normal-team", "model": MODEL,
                                "paper": paper, "fixes": fixes}), encoding="utf-8")
    return sent


def mark(sent):
    # exam.exe saves on the scoreboard; trial runs are moved off it.
    saved = re.search(r"Saved as (\S+)", exam("mark", sent.resolve()))[1]
    result = sent.with_name(sent.name.replace("-fixes", "-result"))
    shutil.move(ROOT / saved, result)
    rows = json.loads(result.read_text(encoding="utf-8"))["bugs"]
    fixes = json.loads(sent.read_text(encoding="utf-8"))["fixes"]
    missed = sorted(b for b in rows if not rows[b]["fixed"])
    print(f"{sent.name[:-11]:26}: {len(rows) - len(missed)}/{len(rows)} fixed, {sum(f['tokens'] for f in fixes)} tokens, "
          f"{sum(f['seconds'] for f in fixes):.0f}s, missed: {', '.join(missed) or 'none'}", flush=True)


def test():
    # One server failure is asked again; a failure that stays is still an error.
    real, wait, left = urllib.request.urlopen, time.sleep, [1]
    def flaky(request, timeout):
        if left[0]:
            left[0] -= 1
            raise urllib.error.HTTPError("x", 500, "x", {}, io.BytesIO(b"pretend failure, part of the test"))
        return io.BytesIO(b'{"response": "hi", "prompt_eval_count": 1, "eval_count": 2}')
    urllib.request.urlopen, time.sleep = flaky, lambda seconds: None
    try:
        assert ask("q", 1) == ("hi", 3)
        left[0] = 9
        try:
            ask("q", 1)
            assert False, "a lasting failure must not be hidden"
        except urllib.error.HTTPError:
            assert left[0] == 6
    finally:
        urllib.request.urlopen, time.sleep = real, wait
    seen = []
    def fake(prompt, seed):
        seen.append(prompt)
        return ["a clue", "Sure!\n```python\ndef f(d):\n    return {bug}\n```"][len(seen) % 2 == 0], 10
    bug = {"id": "x-1", "should": "s", "function": "f", "code": "def f(d): return {answer}", "example": {"args": [1], "expect": 2}}
    done = play([{"ask": "{bug}", "save": "clue"}, {"ask": "{clue} {answer}", "code": True}], bug, 1, fake)
    assert done["code"] == "def f(d):\n    return {bug}\n" and done["tokens"] == 20
    assert seen[1] == "a clue def f(d): return {answer}" and "f(1) should give 2" in seen[0]
    # The free steps, on a program whose example hides the mistake.
    bug = {"id": "x-2", "should": "s", "function": "f", "code": "def f(n):\n    return n > 8", "example": {"args": [9], "expect": True}}
    fixed = "def f(n):\n    return n >= 8\n"
    assert read_tests("1. `f(8) == True`\nassert f(8) == open('x')\nf(7) == False  # below", "f") == [([8], True), ([7], False)]
    assert "unchanged" in check(bug, bug["code"], []) and "f(8) gave False, but True" in check(bug, bug["code"], [([8], True)])
    assert check(bug, fixed, [([8], True)]) == "" and "crash" in check(bug, "def f(n): return 1/0", [])
    for shaky in ("list(set(w))", "[object()]", "random.random()"):
        assert len({repr(run("import random\ndef f(w): return " + shaky, "f", [[["b", "a", "c", "dd", "e"]]])) for _ in range(4)}) == 1, shaky
    assert "never finished" in check(bug, "def f(n):\n    while True: pass", [])
    assert run(bug["code"], "f", [[8]], spy=True)[1] == ["line 2: n=8", "line 2: returns False"]
    card = [{"ask": "a", "code": True}, {"check": True}, {"ask": "{report}", "code": True, "if_bad": True}]
    assert play(card, bug, 1, lambda p, s: (fixed, 10))["tokens"] == 10
    assert play(card, bug, 1, lambda p, s: (bug["code"] if p == "a" else fixed, 10)) | {"seconds": 0} == {"bug": "x-2", "code": fixed, "tokens": 20, "seconds": 0}
    card = [{"ask": "a", "code": True}, {"ask": "j", "judge": True, "limit": 9}, {"ask": "{report}", "code": True, "if_bad": True}]
    assert play(card, bug, 1, lambda p, s, limit=0: ({"a": "x", "j": "ok." if limit == 9 else "no"}[p], 10))["tokens"] == 20
    assert play(card, bug, 1, lambda p, s, limit=0: ({"j": "Rule 2"}.get(p, p), 10))["code"] == "Rule 2\n"
    seeds = []
    play([{"spy": True}] + [{"ask": q, "code": True} for q in ("a", "b", "a")], bug, 1, lambda p, s: (seeds.append((p, s)) or "x", 10))
    assert seeds == [("a", 100), ("b", 100), ("a", 101)]
    print("ok")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("teams", nargs="*")
    p.add_argument("--runs", type=int, default=1)
    p.add_argument("--paper", choices=["practice", "mock"], default="practice")
    p.add_argument("--play", action="store_true")
    p.add_argument("--mark", type=pathlib.Path)
    p.add_argument("--test", action="store_true")
    p.add_argument("--cards", type=pathlib.Path, default=HERE / "cards.json")
    a = p.parse_args()
    cards = json.loads(a.cards.read_text(encoding="utf-8"))
    if a.test:
        return test()
    if a.mark:
        for sent in sorted(a.mark.glob("*-fixes.json")):
            mark(sent)
        return
    if unknown := set(a.teams) - set(cards):
        p.error(f"no card called {', '.join(unknown)}")
    paper = HERE / "papers" / f"{a.paper}.json"
    if not a.play:
        exam("export", a.paper, paper)
    bugs = json.loads(paper.read_text(encoding="utf-8"))
    for team in a.teams or cards:
        for run in range(1, a.runs + 1):
            fixes = [play(cards[team], bug, run) for bug in bugs]
            sent = save(team, run, a.paper, fixes)
            if a.play:
                print(f"{sent.name}: {sum(f['seconds'] for f in fixes):.0f}s", flush=True)
            else:
                mark(sent)


if __name__ == "__main__":
    main()
