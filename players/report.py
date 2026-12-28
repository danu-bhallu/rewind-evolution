"""Turns the study's results into REPORT.md and its charts. The verdicts follow the rules in RESEARCH-PLAN.md.

    python players/report.py --from players/runs --out report
    python players/report.py --test

It reads replays.json, and rewinds.json, final.json and secret.json if they are there. --note is written on every chart.
"""
import argparse, collections, functools, html, json, pathlib, random, statistics
import evolve, replay

WORLDS = {"junk": "#257de0", "clean": "#f47230"}
INK, SOFT, LINE = "#191919", "#666666", "#e3e3e3"
ONE_AI = .8  # what One AI scores against itself


def agreement(designs):
    """replay.agree, but fast enough to repeat a thousand times."""
    n = len(designs)
    return 100 * sum(c * (c - 1) for c in collections.Counter(designs).values()) / (n * (n - 1)) if n > 1 else None


def spread(values):
    """The average, and a 95% interval for it (Student's t, or its normal value above 30)."""
    n, middle = len(values), statistics.mean(values)
    t = [0, 12.71, 4.30, 3.18, 2.78, 2.57, 2.45, 2.36, 2.31, 2.26, 2.23, 2.20, 2.18, 2.16, 2.14, 2.13, 2.12, 2.11, 2.10, 2.09, 2.09,
         2.08, 2.07, 2.07, 2.06, 2.06, 2.06, 2.05, 2.05, 2.05, 2.04]
    half = (t[n - 1] if n <= 31 else 1.96) * statistics.stdev(values) / n ** .5 if n > 1 else float("inf")
    return middle, middle - half, middle + half


@functools.cache
def blind_designs(world, children):
    library = json.loads((evolve.HERE / "genes.json").read_text(encoding="utf-8"))
    return [" > ".join(replay.luck(f"luck-{world}", n, children, library)["design"]) for n in range(2000)]


def repeats(done, children=20):
    """Question 1: does each world agree more than sets of blind evolutions of the same size?"""
    found = {}
    for world in WORLDS:
        designs = [" > ".join(d["design"]) for d in done if d["world"] == world and not d["from"]]
        if len(designs) < 2:
            continue
        dice = random.Random(world)
        blind = blind_designs(world, children)
        rate = agreement(designs)
        lucky = sum(agreement(dice.sample(blind, len(designs))) >= rate for _ in range(1000))
        found[world] = {"n": len(designs), "rate": rate, "chance": agreement(blind), "lucky": lucky, "yes": lucky < 10,
                        "winners": collections.Counter(designs)}
    return found


def alike(done):
    """Do winners with different designs fix the same bugs? For each bug: is a winner closer to the other winners than to
    One AI, tested on the same answers as those winners? One AI itself is left out as a winner."""
    found = {}
    for world in WORLDS:
        mine = [d for d in done if d["world"] == world and not d["from"] and "fresh_by_bug" in d and d["design"] != ["fix"]]
        pairs = [(a["fresh_by_bug"], b["fresh_by_bug"]) for a in mine for b in mine if a["design"] != b["design"]]
        if not pairs:
            continue
        gap = lambda bug, who: 100 / (replay.POOL - evolve.TRIES) * statistics.mean(abs(a[bug][0] - b[bug][who]) for a, b in pairs)
        others, one_ai = ([gap(bug, who) for bug in pairs[0][0]] for who in (0, 1))
        found[world] = {"others": statistics.mean(others), "one_ai": statistics.mean(one_ai), "closer": spread([o - w for w, o in zip(others, one_ai)])}
    return found


def junk_or_clean(done):
    """Question 2: replay 7 draws the same answers in both worlds, so compare them pair by pair."""
    scores = {(d["world"], d["replay"]): d["fresh_score"] for d in done if not d["from"] and "fresh_score" in d}
    pairs = [scores["junk", n] - scores["clean", n] for w, n in scores if w == "junk" and ("clean", n) in scores]
    return spread(pairs) if len(pairs) > 1 else None


def lock_in(rewinds):
    """Question 3: for each world and rewind point, the agreement inside each past; and the change from first to last point."""
    futures = collections.defaultdict(list)
    for d in rewinds:
        if d["from"]:
            futures[d["world"], d["from"], d["replay"]].append(" > ".join(d["design"]))
    found = {}
    for world in WORLDS:
        points = sorted({s for w, s, _ in futures if w == world})
        rates = {s: {n: agreement(f) for (w, at, n), f in futures.items() if (w, at) == (world, s) and len(f) > 1} for s in points}
        if len(points) > 1:
            both = rates[points[0]].keys() & rates[points[-1]].keys()
            found[world] = {"rates": {s: spread(list(r.values())) for s, r in rates.items()}, "rise": spread([rates[points[-1]][n] - rates[points[0]][n] for n in both])}
    return found


def beats(final):
    """The final test: resample the bugs, because 20 tries of one bug are not 20 different bugs."""
    bugs = sorted({row[0] for row in final[0]["rows"]})
    rows = [collections.defaultdict(list) for _ in final]
    for team, mine in zip(final, rows):
        for bug, _, ok, tokens in team["rows"]:
            mine[bug].append((ok, tokens))
    dice, scores = random.Random(1), [[] for _ in final]
    for _ in range(2000):
        some = dice.choices(bugs, k=len(bugs))
        base = [r for bug in some for r in rows[0][bug]]
        for mine, out in zip(rows, scores):
            out.append(evolve.closeness([r for bug in some for r in mine[bug]], base))
    return [(sorted(s)[10], sorted(s)[-11]) for s in scores]  # 99% intervals, because there are 5 chances to be lucky


# ---- charts ----
def svg(title, height, body, note, legend=()):
    text = f'<text x="24" y="34" font-size="18" font-weight="600" fill="{INK}">{html.escape(title)}</text>'
    x = 24
    for name, colour in legend:
        text += f'<circle cx="{x + 5}" cy="58" r="5" fill="{colour}"/><text x="{x + 16}" y="63" font-size="14" fill="{SOFT}">{html.escape(name)}</text>'
        x += 40 + 8 * len(name)
    if note:
        text += f'<text x="696" y="{height - 12}" font-size="13" font-weight="600" text-anchor="end" fill="{INK}">{html.escape(note)}</text>'
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 720 {height}" width="720" height="{height}" role="img" aria-label="{html.escape(title)}" '
            f'font-family="system-ui, Segoe UI, Helvetica, Arial, sans-serif"><rect width="720" height="{height}" rx="8" fill="#fff"/>{text}{body}</svg>')


def label(x, y, text, anchor="start", colour=INK, size=14):
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}" fill="{colour}">{html.escape(str(text))}</text>'


def bars(title, rows, note, legend=()):
    """rows: name, percent, colour"""
    top, scale, body = 84 if legend else 56, 4.1, ""
    for i, (name, value, colour) in enumerate(rows):
        y, w = top + i * 30, max(2, value * scale)
        r = min(4, w / 2)
        body += label(220, y + 14, name, "end")
        body += f'<path d="M230 {y}h{w - r:.1f}q{r} 0 {r} {r}v{18 - 2 * r}q0 {r} -{r} {r}h-{w - r:.1f}z" fill="{colour}"/>' + label(238 + w, y + 14, f"{value:.0f}%")
    return svg(title, top + len(rows) * 30 + 24, f'{body}<path d="M230 {top - 6}v{len(rows) * 30}" stroke="{SOFT}"/>', note, legend)


def lines(title, series, note):
    """series: name -> (colour, {x: (average, low, high)})"""
    xs = sorted({x for _, points in series.values() for x in points})
    at, up, body = lambda x: 80 + 560 * xs.index(x) / max(1, len(xs) - 1), lambda v: 310 - 2.2 * max(0, min(100, v)), ""
    for v in range(0, 101, 25):
        body += f'<path d="M60 {up(v)}H670" stroke="{LINE}"/>' + label(52, up(v) + 5, f"{v}%", "end", SOFT, 13)
    for x in xs:
        body += label(at(x), 334, f"child {x}" if x else "the start", "middle", SOFT, 13)
    for i, (colour, points) in enumerate(series.values()):
        shift = 5 * (2 * i - 1)  # so that the two worlds' intervals don't hide each other
        body += f'<polyline points="{" ".join(f"{at(x) + shift:.1f},{up(p[0]):.1f}" for x, p in sorted(points.items()))}" fill="none" stroke="{colour}" stroke-width="2"/>'
        for x, (v, low, high) in points.items():
            body += f'<path d="M{at(x) + shift:.1f} {up(low):.1f}V{up(high):.1f}" stroke="{colour}" stroke-width="2" opacity=".45"/><circle cx="{at(x) + shift:.1f}" cy="{up(v):.1f}" r="5" fill="{colour}" stroke="#fff" stroke-width="2"/>'
    return svg(title, 372, body + label(360, 356, "Rewound to", "middle", SOFT, 13), note, [(n, c) for n, (c, _) in series.items()])


def ranges(title, rows, line, note):
    """rows: name, value, low, high"""
    most = max(1.2, max(r[3] for r in rows) * 1.05)
    at, end, body = lambda v: 300 + 380 * v / most, 78 + len(rows) * 34, ""
    body += f'<path d="M300 {end}H680" stroke="{LINE}"/><path d="M{at(line):.1f} 66V{end}" stroke="{SOFT}" stroke-width="1.5" stroke-dasharray="6 4"/>' + label(at(line), 60, f"One AI, {line}", "middle", SOFT, 13)
    for v in (x / 2 for x in range(int(most * 2) + 1)):
        body += label(at(v), end + 18, f"{v:g}", "middle", SOFT, 13)
    for i, (name, value, low, high) in enumerate(rows):
        y = 90 + i * 34
        body += label(288, y + 5, name, "end", size=13) + f'<path d="M{at(low):.1f} {y}H{at(high):.1f}" stroke="#257de0" stroke-width="2" opacity=".45"/><circle cx="{at(value):.1f}" cy="{y}" r="5" fill="#257de0" stroke="#fff" stroke-width="2"/>'
    return svg(title, end + 50, body, note)


# ---- the report ----
def table(head, rows):
    return "\n".join("| " + " | ".join(map(str, r)) + " |" for r in [head, ["---"] * len(head), *rows])


def short(design, most=36):
    return design if len(design) <= most else design[:most - 1].rsplit(" > ", 1)[0] + " > …"


def write(done, rewinds, final, library, out, note="", plan="", secret=None):
    out.mkdir(parents=True, exist_ok=True)
    draw = lambda name, picture: (out / f"{name}.svg").write_text(picture, encoding="utf-8", newline="\n")
    found, junk, locked = repeats(done), junk_or_clean(done), lock_in(rewinds)
    parts, short_answers = [], []

    said = {True: "more often than blind luck", False: "no more often than blind luck can explain"}
    answers = [f"In the {w} world, two replays ended with the same team {f['rate']:.0f}% of the time, {said[f['yes']]} ({f['chance']:.0f}%)." for w, f in found.items()]
    short_answers += answers
    draw("repeat", bars("How often two replays end with the same team", [row for w, f in found.items() for row in (
        (f"{w} world", f["rate"], WORLDS[w]), (f"{w} world, blind luck", f["chance"], "#b4b4b4"))], note))
    parts.append("## 1. Does the same team win every time?\n\n" + "\n".join(answers) + "\n\n![How often two replays agree](repeat.svg)\n\n"
        + table(["World", "Replays", "Different winners", "Two agree", "Blind luck", "Blind sets that agree this much"],
                [[w, f["n"], len(f["winners"]), f"{f['rate']:.1f}%", f"{f['chance']:.1f}%", f"{f['lucky']} of 1,000"] for w, f in found.items()])
        + "\n\nThe most common winners:\n\n" + table(["World", "Wins", "Team"], [[w, n, f"`{d}`"] for w, f in found.items() for d, n in f["winners"].most_common(5)]))
    seen = [set(d["design"]) for d in done if d["world"] in WORLDS and not d["from"]]
    shares = sorted(((g, 100 * sum(g in s for s in seen) / len(seen)) for g in library), key=lambda r: (-r[1], r[0]))
    draw("steps", bars("How many winners use each step", [(g, v, "#257de0") for g, v in shares], note))
    parts.append(f"### Which steps do the winners use?\n\nBoth worlds together, {len(seen)} winners.\n\n![How many winners use each step](steps.svg)")

    similar = alike(done)
    if similar:
        told = [f"In the {w} world, winners with different designs " + ("fixed the same bugs as each other more than the same bugs as One AI" if x["closer"][1] > 0
                else "were less like each other than like One AI" if x["closer"][2] < 0 else "weren't clearly more like each other than like One AI") + "." for w, x in similar.items()]
        short_answers += told
        parts.append("### Do different winners fix the same bugs?\n\n" + "\n".join(told) + "\n\n"
            + table(["World", "Gap between two winners", "Gap between a winner and One AI", "Closer by", "95% interval"],
                    [[w, f"{x['others']:.1f}", f"{x['one_ai']:.1f}", f"{x['closer'][0]:+.1f}", f"{x['closer'][1]:+.1f} to {x['closer'][2]:+.1f}"] for w, x in similar.items()])
            + "\n\nA gap of 10 means that, on an average bug, one of them fixes it 10 percentage points more often.")

    if junk:
        middle, low, high = junk
        verdict = "helped" if low > 0 else "hurt" if high < 0 else "made no difference that we can be sure of"
        short_answers.append(f"Useless steps {verdict}.")
        parts.append(f"## 2. Do useless steps help or hurt?\n\nThey {verdict}. On answers that weren't used to choose them, winners of the junk world scored {middle:+.3f} compared with the clean world (95% interval {low:+.3f} to {high:+.3f}).")

    if locked:
        series = {f"{w} world": (WORLDS[w], ({0: (found[w]["rate"],) * 3} if w in found else {}) | x["rates"]) for w, x in locked.items()}
        draw("lock-in", lines("How often two futures of the same past end the same", series, note))
        told = []
        for w, x in locked.items():
            middle, low, high = x["rise"]
            told.append(f"In the {w} world, later rewinds " + ("agreed more, so the winner gets locked in along the way" if low > 0 else "agreed less" if high < 0 else "didn't clearly agree more, so we found no lock-in point")
                        + f" ({middle:+.0f} points from the first rewind point to the last, 95% interval {low:+.0f} to {high:+.0f}).")
        short_answers += told
        parts.append("## 3. When is the winner decided?\n\n" + "\n".join(told) + "\n\n![Agreement for each rewind point](lock-in.svg)\n\n"
            + table(["World", "Rewound to", "Two futures agree", "95% interval"], [[w, f"child {s}", f"{v[0]:.0f}%", f"{max(0, v[1]):.0f}% to {min(100, v[2]):.0f}%"] for w, x in locked.items() for s, v in x["rates"].items()]))

    def winners_test(name, final, title, where, moral, about):
        sure = beats(final)
        good = [t for t, (low, _) in zip(final[1:], sure[1:]) if low > ONE_AI]
        verdict = (f"{len(good)} of the {len(final) - 1} most common winners beat One AI on {where}." if good
                   else f"**None of the most common winners clearly beat One AI on {where}{moral}.**")
        short_answers.insert(len(short_answers) if good else 0, verdict)  # the plan: if it found nothing useful, we say that first
        names = ["One AI" if i == 0 else " > ".join(t["design"]) for i, t in enumerate(final)]
        if len(final) > 1:
            draw(name, ranges(f"{title}: score on {where}", [(short(n), t["score"], *s) for n, t, s in zip(names[1:], final[1:], sure[1:])], ONE_AI, note))
        parts.append(f"## {title}\n\n{verdict}\n\n" + (f"![Scores of the winners]({name}.svg)\n\n" if len(final) > 1 else "")
            + table(["Team", "Replays won", "Fixed", "Tokens for each fix", "Score", "99% interval"],
                    [[f"`{n}`", t["wins"], f"{t['fixed']} of {t['tries']}", f"{t['tokens'] / t['fixed']:,.0f}" if t["fixed"] else "none fixed", f"{t['score']:.2f}", "" if i == 0 else f"{s[0]:.2f} to {s[1]:.2f}"]
                     for i, (n, t, s) in enumerate(zip(names, final, sure))])
            + "\n\nThe score counts bugs fixed and tokens used, and One AI always gets 0.8. " + about)

    if final:
        winners_test("final", final, "4. Are the winners really better?", "new answers", ", so this evolution found nothing useful", "These are the learning bugs with new answers. The secret bugs are a separate test.")
    else:
        parts.append("## 4. Are the winners really better?\n\nThe final test isn't finished yet.")

    if secret:
        winners_test("secret", secret, "5. Do they also win on secret bugs?", "secret bugs", "", "No team ever saw these bugs while it evolved.")

    if "## Predictions" in plan:
        parts.append("## What we predicted\n\n" + plan.split("## Predictions")[1].split("\n## ")[0].strip())
    limits = plan.split("## Known limits")[1].split("\n## ")[0].strip() if "## Known limits" in plan else ""
    text = ("# Rewind Evolution: the results\n\n" + (f"**{note}**\n\n" if note else "")
            + "We evolved teams of AIs that fix small programs. Then we replayed the same evolution many times and changed only the luck.\n\n"
            + "## The short answer\n\n" + "\n".join(f"- {a}" for a in short_answers) + "\n\n" + "\n\n".join(parts)
            + (f"\n\n## Known limits\n\n{limits}" if limits else "")
            + "\n\n## Who made this\n\nDirected by Danish and Aarav. An AI helped to write the code and the text. The rules for judging the results were written before the study started, in [the plan](https://github.com/danu-bhallu/rewind-evolution/blob/main/players/RESEARCH-PLAN.md).\n")
    (out / "REPORT.md").write_text(text, encoding="utf-8", newline="\n")
    return text


def test():
    import tempfile, xml.dom.minidom
    library = json.loads((evolve.HERE / "genes.json").read_text(encoding="utf-8"))
    some = ["aab", "abc", "aaa", "aabb"]
    assert all(abs(agreement(s) - replay.agree(s)) < 1e-9 for s in some) and agreement("a") is None
    assert spread([1, 1, 1]) == (1, 1, 1) and [round(v, 2) for v in spread([1, 2, 3])] == [2, -.48, 4.48]
    main = lambda world, n, design, score: {"world": world, "replay": n, "from": 0, "design": design.split(), "fresh_score": score}
    future = lambda world, start, n, design: {"world": world, "replay": n, "from": start, "design": design.split()}
    blind = [replay.luck(f"luck-{w}", 5000 + n, 20, library)["design"] for w in WORLDS for n in range(40)]
    same = [main(w, n, "fix check retry", s + n % 2 / 100) for w, s in (("junk", .9), ("clean", 1.1)) for n in range(40)]
    luck = [main(w, n, " ".join(blind[n + 40 * i]), .9 + (n + i) % 2 / 10) for i, w in enumerate(WORLDS) for n in range(40)]
    assert all(f["yes"] for f in repeats(same).values()) and not any(f["yes"] for f in repeats(luck).values())
    assert junk_or_clean(same)[2] < 0 and junk_or_clean(luck)[1] < 0 < junk_or_clean(luck)[2]
    # Winners that all learned the same 10 bugs, winners that each learned their own 10, and winners that learned nothing.
    dice = random.Random(4)
    def fixes(learned):
        return {f"b{b}": [sum(dice.random() < (.9 if b in learned else .4) for _ in range(5)), sum(dice.random() < .4 for _ in range(5))] for b in range(30)}
    groups = [[main("clean", n, d, 1) | {"fresh_by_bug": fixes(learned())} for n, d in enumerate(["rewrite", "fix-by-rules", "fix-by-edges", "fix check retry"] * 10)]
              for learned in (lambda: range(10), lambda: dice.sample(range(30), 10), lambda: ())]
    same_bugs, own_bugs, nothing = (alike(g)["clean"]["closer"] for g in groups)
    assert same_bugs[1] > 0 and own_bugs[1] < 0 and nothing[1] < 0 < nothing[2] and alike(same) == {}
    assert alike([d | {"design": ["fix"]} for d in groups[0]]) == {}
    later = [future("clean", s, n, "fix" if s == 20 or b % 2 else f"rewrite again{b}") for s in (5, 20) for n in range(10) for b in range(10)]
    assert lock_in(later)["clean"]["rise"][1] > 0 and lock_in([d | {"design": ["fix"]} for d in later])["clean"]["rise"] == (0, 0, 0)
    dice = random.Random(3)
    def team(design, chance):
        rows = [[f"b{b}", n, dice.random() < chance, 100] for b in range(30) for n in range(20)]
        return {"design": design.split(), "wins": 3, "fixed": sum(r[2] for r in rows), "tries": 600, "tokens": 60000, "score": evolve.closeness([r[2:] for r in rows], base) if design != "fix" else ONE_AI, "rows": rows}
    base = None
    one = team("fix", .4)
    base = [r[2:] for r in one["rows"]]
    better, equal = team("rewrite", .8), team("fix-by-edges", .4)
    sure = beats([one, better, equal])
    assert abs(sure[0][0] - ONE_AI) < 1e-9 and sure[1][0] > ONE_AI > sure[2][0]
    with tempfile.TemporaryDirectory() as folder:
        out = pathlib.Path(folder)
        text = write(same, later, [one, equal], library, out, "Pretend <numbers>", "## Predictions\n\n- A: x\n\n## Changes")
        first = text.split("## The short answer\n\n")[1]
        assert first.startswith("- **None of the most common winners") and "- A: x" in text and "Useless steps hurt" in text
        for picture in ("repeat", "steps", "lock-in", "final"):
            assert "Pretend &lt;numbers&gt;" in (out / f"{picture}.svg").read_text(encoding="utf-8")
            xml.dom.minidom.parse(str(out / f"{picture}.svg"))
        assert "fixed the same bugs as each other" in write(groups[0], [], None, library, out)
        assert "1 of the 1 most common winners beat One AI" in write(luck, [], [one, better], library, out)
        text = write(luck, [], [one, better], library, out, secret=[one, equal])
        assert "None of the most common winners clearly beat One AI on secret bugs.**" in text and "](secret.svg)" in text and (out / "secret.svg").exists()
        assert "isn't finished yet" in write(luck, [], None, library, out)
    print("ok")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--from", dest="folder", type=pathlib.Path, default=evolve.HERE / "runs")
    p.add_argument("--out", type=pathlib.Path, default=evolve.ROOT / "report")
    p.add_argument("--note", default="")
    p.add_argument("--test", action="store_true")
    a = p.parse_args()
    if a.test:
        return test()
    read = lambda name: json.loads((a.folder / name).read_text(encoding="utf-8")) if (a.folder / name).exists() else None
    library = json.loads((evolve.HERE / "genes.json").read_text(encoding="utf-8"))
    print(write(read("replays.json"), read("rewinds.json") or [], read("final.json"), library, a.out, a.note, (evolve.HERE / "RESEARCH-PLAN.md").read_text(encoding="utf-8"), read("secret.json")))


if __name__ == "__main__":
    main()
