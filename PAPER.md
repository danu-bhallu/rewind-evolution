# Evolution Plays Dice: does the same AI team win every time?

**Danish and Aarav** · 29 December 2026

## The simple version

**Imagine a cook with one recipe.** You change one small thing in it. If the food gets better, you keep the change. If not, you throw it away. Do that 20 times, and you may end up with a better recipe. That is evolution.

Now go back to the first recipe and do it all again. **Would you end up with the same recipe?** That is our question.

**Our cook is a small AI.** Its job is to repair broken computer programs. Its recipe is a list of steps, such as "write a repair, test it, try again if it failed". We call that list a team.

We started 100 times from the same recipe. The rules never changed, only the luck: which changes were tried, and which answers the AI happened to give.

![100 lines leave one plain AI and end at 12 different winning teams](figures/same-start.svg)

**Figure 1. Same start, different winners.** Each line is one of the 100 runs without useless steps. Blue runs found something better. Gray runs ended with the plain AI they started from. Section 1 explains the names of the steps.

**What we found:**

1. **Luck matters a lot.** The 100 runs ended with 12 different winners. If you pick two runs, they have the same winner only about 16 times out of 100. With no selection at all it would be about 1 in 100, so evolution isn't pure luck either.
2. **Useless steps get evolution stuck.** We ran it 100 more times and allowed steps that do nothing, like stirring an empty pot. Now 79 of the 100 runs ended with the recipe they started from. Without useless steps it was 21.
3. **Winning at home isn't enough.** We gave the four most common new recipes, and the first one, 20 problems that none of them had seen. Only one new recipe was clearly better than the first. It repaired about 53 of every 100 tries, and the first recipe about 43.
4. **The best recipe was simple:** write a repair, test it, and try again if it failed.

**Why it matters:** people use evolution to build AI teams, and often show only the one that won. Our results say: ask how many times they ran it. With different luck, another team might have won.

We tested one small AI on one kind of job, so we don't know if this is true everywhere.

## Summary with the numbers

Some systems improve teams of AIs by evolution: they change a team a little, keep it if it gets better, and repeat. Usually we only see one such evolution. If it ran again with different luck, would the same team win?

We evolved small teams that fix broken Python programs, and replayed the same evolution 200 times, changing only the luck. In half of the replays a team could carry useless steps ("junk"). In the other half it couldn't ("clean").

- **Clean world:** two replays ended with the same team only 16% of the time. That is far more than blind luck (1%), but most reruns still gave a different team.
- **Junk world:** two replays agreed 64% of the time (blind luck: 31%). This is mostly because evolution got stuck: 79 of 100 replays ended where they began, with a single plain AI.
- **Useless steps hurt.** Winners of the junk world scored lower on answers that weren't used to choose them.
- **Lock-in:** in the clean world the winner seems to be decided bit by bit, but part of that comes from evolutions that ran out of changes. In the junk world we found no such trend.
- **Are the winners really better than one AI?** On 600 new tries each, 3 of the 4 most common evolved teams clearly beat one plain AI. They fixed 5 to 10 percentage points more, for 26% to 47% more tokens per fix. These were the bugs they evolved on. On 20 secret bugs only one still clearly won: `fix > check > again`, the evolved team that won most often. It fixed 52.8% of 400 tries, one plain AI 42.5%, for 18% more tokens per fix.

## 1. How it works

**The task.** 30 short Python programs, each with one mistake, a description and at least 12 checks. The AI sees one check as an example. The others are hidden.

**The AI.** `qwen2.5-coder:3b`, a small free model.

**A team** is a list of steps, for example `fix > check > again`: write a fix, run it on the example, and try again if that failed. There are 14 possible steps: five are Danish's ideas, and an AI wrote the others.

![Fix, then check. If it works, hand it in. If it fails, try again once](figures/winner.svg)

**Figure 2. The team `fix > check > again`.** The evolved team that won most often.

The steps that matter most in this paper:

| Step | What it does |
| --- | --- |
| `fix` | Writes a repair |
| `fix-by-edges` | Writes a repair and thinks about tricky values, such as empty, zero or equal ones |
| `fix-by-rules` | Writes a repair and compares the code with every rule in the description |
| `check` | Runs the repair on the example |
| `again` | If the check failed, starts fresh and writes a new repair |
| `retry` | If the check failed, writes a new repair after seeing the last one and what happened when it ran |

**Evolution.** Every replay starts from one plain AI (`fix`). A child is its parent with one small change. It lives if it scores at least 5% better than its parent on one half of the bugs and again on the other half. A child that plays exactly like its parent takes its place. The score counts bugs fixed and tokens used, and one plain AI always gets 0.8.

**Two worlds.** In the junk world a team may have steps whose result nothing uses. In the clean world such a child is never born.

**Replays.** We saved every answer of the AI, up to 8 for each question. Each replay draws its own 3 answers per bug to choose a winner, and the other 5 to score it. So we can repeat every replay exactly, without the AI.

**Rewinds.** For 10 replays in each world we went back to the moment after child 5, 10 and 20, and played 10 new futures from each: 600 futures.

**Blind luck.** The same changes with no selection: every child lives and the winner is picked at random. Without this we couldn't tell evolution repeating itself from chance.

**Rules first.** The questions, the measures and the rules for judging them were public before the first result of the study. The rule for the secret bugs came later: after the main study, but before that test. Every change is dated in the plan.

![A loop: change one step, test, keep it if better, up to 20 children, then rewind to the start](figures/evolution.svg)

**Figure 3. One evolution, then the rewind.** If a child is gone, its parent stays and gets another try. We repeat all of this 100 times in each world.

## 2. Results

### 2.1 Does the same team win again?

| World | Replays | Different winners | Two agree | Blind luck |
| --- | --- | --- | --- | --- |
| Junk | 100 | 5 | 64.0% | 30.9% |
| Clean | 100 | 12 | 16.3% | 1.1% |

None of 1,000 blind sets of the same size agreed as often as the real replays, in either world. By the rule in our plan, evolution repeats itself more than chance in both.

![Two runs agree 16.3% of the time in the clean world and 64.0% in the junk world, against 1.1% and 30.9% with no selection](figures/agreement.svg)

**Figure 4. How often two runs end with the same team.** Gray shows blind luck: the same changes, but no selection.

But the two numbers mean different things. In the junk world the common winner is the starting point itself. If we leave out replays that ended as one plain AI, the junk world agrees 42% of the time (only 21 replays) and the clean world 19% (79 replays). We added this look after seeing the results.

| Junk world | Wins | Clean world | Wins |
| --- | --- | --- | --- |
| `fix` (one plain AI) | 79 | `fix > check > again` | 27 |
| `fix-by-edges` | 13 | `fix` (one plain AI) | 21 |
| `fix > check > again` | 5 | `fix-by-edges` | 17 |
| `fix > check > retry` | 2 | `fix > check > retry` | 11 |
| `fix-by-edges > check > again` | 1 | `fix-by-edges > check > again` | 8 |

Useless steps are removed before we compare teams. The other 16 clean winners were 7 more designs.

### 2.2 Useless steps hurt

On answers that weren't used to choose them, junk winners scored 0.820 and clean winners 0.885. The difference is −0.065 (95% interval −0.079 to −0.051).

**Why?** We looked at this after seeing the results. In the junk world, 1,410 of the 2,000 children were the same team as their parent once useless steps were removed. Only about 4 of the 20 children in a replay were designs that replay hadn't seen before. In the clean world it was about 17. So junk didn't make teams worse by itself. It used up evolution's tries.

This is partly what one would expect from our rules, and we say so. What we add is how big it was: evolution got past one plain AI in 21 of 100 replays with junk, and in 79 of 100 without.

![79 of 100 clean runs got past the start, and 21 of 100 junk runs](figures/stuck.svg)

**Figure 5. Useless steps get evolution stuck.** Each square is one run.

### 2.3 When is the winner decided?

How often two futures of the same past end with the same team:

| World | After child 5 | After child 10 | After child 20 | Rise |
| --- | --- | --- | --- | --- |
| Clean | 28% | 44% | 70% | +42 points (95% interval +15 to +69) |
| Junk | 67% | 70% | 59% | −8 points (−28 to +12) |

In the clean world the later we rewind, the more often the futures agree. We see a gradual rise, not one moment. With only 10 pasts, the size of the rise is uncertain.

**Part of this rise isn't real lock-in.** 87 of the 300 clean futures ended early, because they had no changes left to try, and that makes futures agree. We saw this after the results. Without those 87, the futures still agree more after later rewinds (27%, 38% and 50%), but the rise is about half as big: +23 points (95% interval +2 to +48), with only 6 pasts left to compare. So this is a sign, not a proof.

![Agreement after later rewinds rises in the clean world and doesn't in the junk world](figures/rewind.svg)

**Figure 6. How often two futures of the same past agree.** The pale line leaves out runs that ended early because nothing was left to try.

### 2.4 Do different winners fix the same bugs?

No sign of it. Winners with different designs were less like each other than like one plain AI, in both worlds. So they don't seem to be different roads to the same skill.

### 2.5 Are the winners really better on bugs they know?

The 5 most common winners played every learning bug 20 more times. One of the 5 is the plain AI itself.

| Team | Fixed | Tokens for each fix | Score | 99% interval |
| --- | --- | --- | --- | --- |
| `fix` (one plain AI) | 267 of 600 (44.5%) | 543 | 0.80 | |
| `fix > check > again` | 297 of 600 (49.5%) | 684 | 0.89 | 0.83 to 0.99 |
| `fix-by-edges` | 297 of 600 (49.5%) | 634 | 0.89 | 0.74 to 1.18 |
| `fix > check > retry` | 304 of 600 (50.7%) | 798 | 0.91 | 0.84 to 1.02 |
| `fix-by-edges > check > again` | 324 of 600 (54.0%) | 729 | 0.97 | 0.82 to 1.25 |

By the rule in our plan, a team is better only if its whole interval is above 0.8. Three of the four evolved teams pass. `fix-by-edges` doesn't, although it fixed as many bugs as `fix > check > again`: its gains depend more on which bugs we picked.

The gain is real but small, and it isn't free. At these costs our score only counts bugs fixed, because it ignores extra tokens up to 1.5 times the cost per fix. Counted by tokens for each fix, one plain AI is still the cheapest.

### 2.6 Do they also win on secret bugs?

No team saw these 20 bugs while it evolved. Each team played every bug 20 times.

| Team | Fixed | Tokens for each fix | Score | 99% interval |
| --- | --- | --- | --- | --- |
| `fix` (one plain AI) | 170 of 400 (42.5%) | 771 | 0.80 | |
| `fix > check > again` | 211 of 400 (52.8%) | 908 | 0.99 | 0.88 to 1.14 |
| `fix-by-edges` | 165 of 400 (41.3%) | 941 | 0.78 | 0.58 to 1.00 |
| `fix > check > retry` | 183 of 400 (45.8%) | 1,273 | 0.86 | 0.76 to 0.92 |
| `fix-by-edges > check > again` | 200 of 400 (50.0%) | 1,039 | 0.94 | 0.78 to 1.18 |

Only `fix > check > again` passes our rule. It fixed more tries than one plain AI on 12 of the 20 bugs, and fewer on none. It was also the evolved team that won the most replays: 32, just ahead of `fix-by-edges` with 30.

The best team on the learning bugs, `fix-by-edges > check > again`, came second here and doesn't pass. `fix-by-edges` alone lost its whole lead. `fix > check > retry` never lost a fix that one plain AI had, but it won only 13 extra ones in 400 tries, and each fix cost 65% more tokens. That cost is what pulls its interval below 0.8. Not passing doesn't prove that a team is no better: with 20 bugs the intervals are wide.

![Scores with intervals. Three teams pass on the known bugs, only fix, check, again on the secret bugs](figures/tests.svg)

**Figure 7. The four evolved teams in both tests.** A team is clearly better only if its whole line is to the right of 0.8.

## 3. What we predicted

| | Danish | Aarav | Result |
| --- | --- | --- | --- |
| Same team again? | Mostly different | Mostly the same | Different in the clean world, the same in the junk world |
| Useless steps | no bet | They hurt | They hurt |
| Decided when? | no bet | In the middle | No single moment found |
| Best step | Doubter | Dreamer | Neither was in any of the 200 winners |

Danish wrote his before the study started. Aarav sent his 8 minutes after the start, before the first round was finished.

## 4. What this means

- **One evolution is one roll of the dice.** In our clean world, a rerun gave a different winner more often than not. A report about "the" evolved team should say how many times it was evolved.
- **Look for useless steps.** They can quietly eat most of the search, and make the result look more repeatable than it is.
- **Test winners on new problems.** Three evolved teams beat one plain AI on the bugs they grew up with. Only one of them clearly did on new bugs.
- **Agreement alone proves little.** Our most repeatable world was the one where evolution got stuck.

We only tested one small AI on one kind of task. We don't know if this holds for others.

## 5. Limits

- One small AI, one kind of task, 14 steps and short evolutions of up to 20 children.
- **Clean replays sometimes got fewer children.** We planned 20 for each, but 30 of the 100 clean replays ended early, because every living team had tried all its changes. The average was 17.1. All 21 clean replays that ended as one plain AI stopped this way, after 9.0 children on average: every small change to one plain AI had failed, and nothing was left to try. The junk world got more children and still did worse, so this doesn't explain why junk hurt. It can affect how often clean replays agree, and it makes the lock-in result weaker (see 2.3).
- Replays share a pool of 8 saved answers for each question. They draw different ones, but they aren't fully independent.
- In three learning bugs the original mistake fails only one or two of the 12 checks.
- An AI wrote most of the steps, and "run it and try again" was already known to work. Evolution only put steps together.
- A team that starts with `fix` gives the same first answer as one plain AI on the same try, and only goes on if that answer fails the example. So `fix > check > again` can hardly do worse. That makes our rule easier for such teams: they fail it only if the extra fixes are too few or cost too much. The real question is whether the gain is worth the extra tokens.
- The commit that locked the secret bugs was replaced after the main results were seen, to change its message and its README. The new one has the same bugs folder ID, but the first one is private, so readers can't check that by themselves.
- The secret bugs were written in a chat that had read the list of steps, though none was chosen to suit or hurt a step.

## 6. Earlier work

**Replaying evolution is an old idea.** Biologists have long asked if life would turn out the same if its tape were played again, and tested it with living things ([Blount, Lenski and Losos, 2018](https://doi.org/10.1126/science.aam5979)).

**The closest method** is by [Ferguson and Lalejini](https://arxiv.org/abs/2608.09833). They restarted evolutions of small programs from many points in the middle, to find the moments that made success likely. There was no AI model in it, and they didn't ask if the same design wins.

**The closest system** is [Feedback Over Form](https://arxiv.org/abs/2604.21950). It evolved pipelines of small AI models that write code, and found that running the code and trying again was the part that mattered most. Our best team points the same way. Three of its searches finished: two ended with that plain loop, and one added a step that studies the error. It didn't replay a search many times or compare the winners with chance.

**Other neighbours:**

- [Evolution or Illusion?](https://arxiv.org/abs/2609.19799) ran evolutions of programs with 40 seeds. The method that looked best could change with the number of seeds. It compared scores, not designs.
- [Digital Red Queen](https://arxiv.org/abs/2601.03335) compared 96 evolutions of programs from different starting programs. Their behaviour became more alike, but their code didn't.
- [What Do Evolutionary Coding Agents Evolve?](https://arxiv.org/abs/2605.20086) studied 121 evolutions of programs by AI models, and asked for single breakthrough steps again.
- [Mutation Without Variation](https://arxiv.org/abs/2606.05408) let AI models change programs again and again without choosing the best, and saw the same forms come back.
- [Mining the Design Space of Multi-Agent Workflows](https://arxiv.org/abs/2610.31709) ran searches for AI teams 5 times per setting, to learn which designs work.
- [The Illusion of Multi-Agent Advantage](https://arxiv.org/abs/2606.13003) found that automatically designed AI teams rarely beat one AI that gets the same budget.
- [Evolving Agent Teams](https://arxiv.org/abs/2610.36848) improves teams of coding agents, with two runs per setting.

**What is new here is the combination.** To our knowledge, no earlier study replays the evolution of AI teams many times from the same start and from points in the middle, and compares how often the same team wins with blind luck. We searched until 29 December 2026, but may have missed something.

## 7. Repeat it yourself

The code, the plan, the 30 learning bugs, all results and every saved answer of the AI are at [github.com/danu-bhallu/rewind-evolution](https://github.com/danu-bhallu/rewind-evolution), under the MIT license. Its README shows how to repeat every replay without an AI. The 20 secret bugs are at [github.com/aarav17022012-prog/secret-bugs](https://github.com/aarav17022012-prog/secret-bugs).

No experts have reviewed this paper yet. If you find a mistake, please open an issue there.

## Who did what

Danish and Aarav directed the study, chose the question and made the decisions. Five of the 14 steps are Danish's ideas. Aarav directed the work on the checks and the secret bugs. An AI assistant (Claude) wrote the code and most of the text, and helped to design the study.
