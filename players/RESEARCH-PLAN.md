# Rewind Evolution: the plan

*Written on 26 December 2026, while the first 2-hour trial was still running and before we saw any of its results. If we change this plan later, we add the change at the bottom with the date and the reason.*

By Danish and Aarav. An AI helped to write the code and the text.

## Questions

1. **Does evolution repeat itself?** Start from the same single AI, change only the luck, and see how often the same team design wins.
2. **Do useless steps help or hurt?** Compare a world that allows them ("junk") with one that doesn't ("clean").
3. **When is the winner locked in?** Rewind to the start, and to the moments after child 5, 10 and 20. From each moment, play many new futures.

## How it works

- The AI is `qwen2.5-coder:3b`, a small free model. Its job is to fix 30 small broken Python programs.
- A team is a list of steps from `genes.json` (14 steps). A child differs from its parent by one small change.
- A child lives if it's at least 5% better than its parent on both halves of the bugs, or if it plays exactly like its parent. In the second case it takes the parent's place. "Better" uses our score, which counts bugs fixed and tokens used.
- Every future gets the same number of new children, 20. Otherwise late rewinds would agree only because they had less time.
- A rewind keeps only the teams that were alive at that moment. Everything after it gets new luck, and changes that failed before may be tried again.
- Each question to the AI has up to 8 saved answers. A replay uses 3 per bug to choose its winner, and the other 5 to score it.

## What we measure

- **Repeatability:** how often two replays end with the same design. Steps that nothing uses are removed before comparing.
- **Chance level:** the same number with no selection at all, where every child lives and the winner is picked blindly. In 300 test replays each, this was already 34% in the junk world and 1% in the clean world. **We only say that evolution repeats itself if it clearly beats this.**
- **Junk or clean:** the average score of the winners on answers that weren't used to choose them.
- **Lock-in:** how often two futures of the same past end the same, for each rewind point.
- **Final test:** the 5 most common winners play every bug 20 more times (600 tries each), and then Aarav's 20 secret bugs.

## Size

At least 100 replays in each world. At least 10 pasts with 10 futures for each rewind point. If we can't afford this, we say so in the report.

## What would prove us wrong

- If the replays don't agree more often than chance, evolution doesn't repeat itself here.
- If agreement doesn't rise with later rewinds, there is no lock-in point.
- If the winners don't beat One AI on new answers, this evolution found nothing useful, and we say that first.

## Known limits

- One small AI, one kind of task and 14 steps. We want to repeat the main test with a second small AI.
- An AI wrote most of the steps, and some already hold good ideas, such as "run it and try again". Evolution only puts them together.
- The learning bugs are short. Since 27 December, before the full study, each has 12 checks. In three of them (grids-3, grids-4, lists-4), the original mistake fails only one or two of those.
- Nobody has tried the 20 secret bugs with the small AI, so their difficulty is a guess. They were also written in a chat that had read the list of steps, though none was chosen to suit or hurt a step.

## Closest earlier work

From searches on 25, 26 and 27 December 2026. We search again before we publish. We read parts of these papers, not every page.

- **Repeated evolutions of programs, not teams:** [Digital Red Queen](https://arxiv.org/abs/2601.03335) compared 96 evolutions with different starting programs. Their behaviour became more alike, but their code didn't.
- **Replaying one moment:** [EvoReplay](https://arxiv.org/abs/2605.20086) went back to breakthroughs in evolutions of programs and asked the same question again. The score often came back, but almost never the same program. It didn't play whole new futures from there.
- **No selection:** [Mutation Without Variation](https://arxiv.org/abs/2606.05408) followed chains of small AI-made changes to programs without choosing the best. They drifted to a few similar programs.
- **Evolving small-model teams:** [arXiv 2604.21950](https://arxiv.org/abs/2604.21950) compared a few evolutions of 1 to 3B model pipelines, and most ended as the same write, run and retry loop.
- **Evolving teams of large models:** [Evolving Agent Teams](https://arxiv.org/abs/2610.36848) improves teams of coding agents. We saw no test of whether the same team comes back.

**What we may say:** "To our knowledge, this is the first study that replays the evolution of AI teams many times from the same start and from points in the middle, and compares the winners with blind luck."
**What we may not say:** that we're the first to evolve AI teams, to repeat an AI-driven evolution, or to replay part of one.

## Predictions

Written by each person before seeing results.

- Danish: a team with Doubter (`doubt`) in it wins most often, and most replays end with different designs. Written on 26 December 2026, before the main study started.
- Aarav: most replays end with the same team, useless steps hurt, the winner is decided in the middle, and a team with Dreamer (`dream`) wins most often. Sent on 27 December 2026 at 20:59 Indian time, 8 minutes after the study started and before its first round was finished.

## Changes to this plan

**26 December 2026, before the main study: how we judge each answer.** The plan said "clearly" without saying what that means. These rules are now fixed in `report.py`, which writes the report by itself.

- **Repeats itself:** we make 1,000 sets of blind evolutions, each as big as our real set. The real replays must agree more than at least 991 of them. Each world is judged alone.
- **Junk or clean:** replay 7 in one world is compared with replay 7 in the other, because they draw the same answers. We name a winner only if the 95% interval of the difference leaves out zero.
- **Lock-in:** for each of the 10 pasts, we take the agreement after child 20 minus the agreement after child 5. We say there's lock-in only if the 95% interval of that rise is above zero.
- **Better than One AI:** a team's score in the final test must stay above One AI's 0.8 in its whole 99% interval, made by drawing the 30 bugs again 2,000 times. It's 99% because 5 teams get a chance to be lucky.
- **Which 5 teams:** the most common winners of the replays from the start, both worlds together.
- **The final test** starts by itself, and only when all 200 main replays are finished.

**27 December 2026, before the main study: one more question.** Digital Red Queen found evolved programs that behave alike while their code stays different, so we ask the same about teams: **do winners with different designs fix the same bugs?**

- For each bug, we take how often a winner fixed it in its 5 scoring tries. We compare that with every winner of another design in the same world, and with One AI on the same answers as that other winner.
- We say different winners fix the same bugs only if they're closer to each other than to One AI, and the 95% interval over the 30 bugs is above zero.
- Without One AI to compare with, teams would look alike only because some bugs are easy. Replays won by One AI itself are left out.
- This is an extra question. It doesn't change the other three.

**27 December 2026, before the main study: the same result on every computer.** A program that returns a Python set could print it in a different order each time, so computers could disagree about the same program. Python's order is now fixed, and all computers use the same version. We tested the whole chain with a tiny race of 6 bugs, 4 replays and 3 children. Its results aren't used.

**27 December 2026, during the first rounds and before we looked at any results: the secret bugs are locked.** Aarav finished the 20 secret bugs and won't change them from here on. They are in his private project, at commit `f4c988552c8d922d7a99053a5febe8a1422fead7`. When we publish them, anyone can check that this ID still matches.

**28 December 2026, after the main study and before the final test and the secret bugs: how we judge the secret bugs.** The plan named this test but not its size or its rule. It works like the final test: the same teams play each of the 20 bugs 20 times (400 tries each), and a team is better than One AI only if its whole 99% interval is above 0.8, made by drawing the 20 bugs again 2,000 times. We had already seen which teams won the replays, but no result of either test.

**28 December 2026, after the results of the main study and the final test, but before the secret bugs were played: the commit of the secret bugs was replaced.** The new one is `1680b6a43fc27ed1fd8f5c906c8158b8f658dc76`, in a project called secret-bugs. Aarav took the mentions of AI tools out of the commit message and the README. He says that the 20 bugs didn't change: their folder has the Git ID `409f786fa2bff303c53fe61f923d2421d86dadc1` in both commits, and the test checks that ID before it starts. The first commit, `f4c9885`, stays private, so other people can't check by themselves that the bugs are the same. That makes this proof weaker than we planned.

**28 December 2026, after all results: two things we found that weren't in the plan.** First, 30 of the 100 clean replays ended before child 20, because every living team had tried all its allowed changes. We had planned 20 children for each. The same happened to 87 of the 300 clean futures, and to all 10 futures of 4 pasts at the last rewind point. Without those 87, the clean futures still agree more after later rewinds (27%, 38% and 50%), but the rise is smaller: +23 points instead of +42, with only 6 pasts left to compare (95% interval +2 to +48). Second, we looked at why useless steps hurt: in the junk world only about 4 of the 20 children in a replay were designs that this replay hadn't seen before, once useless steps are removed. In the clean world it was about 17. We looked at this after seeing the results, so it's an explanation to test again, not a planned result.

**28 December 2026: the last search for earlier work.** We still found no study like ours. The closest new one is by [Ferguson and Lalejini](https://arxiv.org/abs/2608.09833): they restarted evolutions of small programs from points in the middle, without an AI model. So we may not say that we're the first to rewind an evolution. What is new, to our knowledge, is the combination: AI teams, many replays, rewinds to the middle and a comparison with blind luck.
