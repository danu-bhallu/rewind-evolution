# Rewind Evolution: the results

We evolved teams of AIs that fix small programs. Then we replayed the same evolution many times and changed only the luck.

## The short answer

- In the junk world, two replays ended with the same team 64% of the time, more often than blind luck (31%).
- In the clean world, two replays ended with the same team 16% of the time, more often than blind luck (1%).
- In the junk world, winners with different designs were less like each other than like One AI.
- In the clean world, winners with different designs were less like each other than like One AI.
- Useless steps hurt.
- In the junk world, later rewinds didn't clearly agree more, so we found no lock-in point (-8 points from the first rewind point to the last, 95% interval -28 to +12).
- In the clean world, later rewinds agreed more, so the winner gets locked in along the way (+42 points from the first rewind point to the last, 95% interval +15 to +69).
- 3 of the 4 most common winners beat One AI on new answers.
- 1 of the 4 most common winners beat One AI on secret bugs.

## 1. Does the same team win every time?

In the junk world, two replays ended with the same team 64% of the time, more often than blind luck (31%).
In the clean world, two replays ended with the same team 16% of the time, more often than blind luck (1%).

![How often two replays agree](repeat.svg)

| World | Replays | Different winners | Two agree | Blind luck | Blind sets that agree this much |
| --- | --- | --- | --- | --- | --- |
| junk | 100 | 5 | 64.0% | 30.9% | 0 of 1,000 |
| clean | 100 | 12 | 16.3% | 1.1% | 0 of 1,000 |

The most common winners:

| World | Wins | Team |
| --- | --- | --- |
| junk | 79 | `fix` |
| junk | 13 | `fix-by-edges` |
| junk | 5 | `fix > check > again` |
| junk | 2 | `fix > check > retry` |
| junk | 1 | `fix-by-edges > check > again` |
| clean | 27 | `fix > check > again` |
| clean | 21 | `fix` |
| clean | 17 | `fix-by-edges` |
| clean | 11 | `fix > check > retry` |
| clean | 8 | `fix-by-edges > check > again` |

### Which steps do the winners use?

Both worlds together, 200 winners.

![How many winners use each step](steps.svg)

### Do different winners fix the same bugs?

In the junk world, winners with different designs were less like each other than like One AI.
In the clean world, winners with different designs were less like each other than like One AI.

| World | Gap between two winners | Gap between a winner and One AI | Closer by | 95% interval |
| --- | --- | --- | --- | --- |
| junk | 20.2 | 15.5 | -4.7 | -8.1 to -1.3 |
| clean | 17.1 | 14.6 | -2.5 | -4.6 to -0.4 |

A gap of 10 means that, on an average bug, one of them fixes it 10 percentage points more often.

## 2. Do useless steps help or hurt?

They hurt. On answers that weren't used to choose them, winners of the junk world scored -0.065 compared with the clean world (95% interval -0.079 to -0.051).

## 3. When is the winner decided?

In the junk world, later rewinds didn't clearly agree more, so we found no lock-in point (-8 points from the first rewind point to the last, 95% interval -28 to +12).
In the clean world, later rewinds agreed more, so the winner gets locked in along the way (+42 points from the first rewind point to the last, 95% interval +15 to +69).

**Added by hand:** part of this rise isn't real lock-in. 87 of the 300 clean futures ran out of changes and ended early. Without them the rise is +23 points (95% interval +2 to +48), with only 6 pasts left to compare.

![Agreement for each rewind point](lock-in.svg)

| World | Rewound to | Two futures agree | 95% interval |
| --- | --- | --- | --- |
| junk | child 5 | 67% | 50% to 84% |
| junk | child 10 | 70% | 53% to 87% |
| junk | child 20 | 59% | 44% to 74% |
| clean | child 5 | 28% | 17% to 39% |
| clean | child 10 | 44% | 21% to 66% |
| clean | child 20 | 70% | 48% to 93% |

## 4. Are the winners really better?

3 of the 4 most common winners beat One AI on new answers.

![Scores of the winners](final.svg)

| Team | Replays won | Fixed | Tokens for each fix | Score | 99% interval |
| --- | --- | --- | --- | --- | --- |
| `One AI` | 100 | 267 of 600 | 543 | 0.80 |  |
| `fix > check > again` | 32 | 297 of 600 | 684 | 0.89 | 0.83 to 0.99 |
| `fix-by-edges` | 30 | 297 of 600 | 634 | 0.89 | 0.74 to 1.18 |
| `fix > check > retry` | 13 | 304 of 600 | 798 | 0.91 | 0.84 to 1.02 |
| `fix-by-edges > check > again` | 9 | 324 of 600 | 729 | 0.97 | 0.82 to 1.25 |

The score counts bugs fixed and tokens used, and One AI always gets 0.8. These are the learning bugs with new answers. The secret bugs are a separate test.

## 5. Do they also win on secret bugs?

1 of the 4 most common winners beat One AI on secret bugs.

![Scores of the winners](secret.svg)

| Team | Replays won | Fixed | Tokens for each fix | Score | 99% interval |
| --- | --- | --- | --- | --- | --- |
| `One AI` | 100 | 170 of 400 | 771 | 0.80 |  |
| `fix > check > again` | 32 | 211 of 400 | 908 | 0.99 | 0.88 to 1.14 |
| `fix-by-edges` | 30 | 165 of 400 | 941 | 0.78 | 0.58 to 1.00 |
| `fix > check > retry` | 13 | 183 of 400 | 1,273 | 0.86 | 0.76 to 0.92 |
| `fix-by-edges > check > again` | 9 | 200 of 400 | 1,039 | 0.94 | 0.78 to 1.18 |

The score counts bugs fixed and tokens used, and One AI always gets 0.8. No team ever saw these bugs while it evolved.

## What we predicted

Written by each person before seeing results.

- Danish: a team with Doubter (`doubt`) in it wins most often, and most replays end with different designs. Written on 26 December 2026, before the main study started.
- Aarav: most replays end with the same team, useless steps hurt, the winner is decided in the middle, and a team with Dreamer (`dream`) wins most often. Sent on 27 December 2026 at 20:59 Indian time, 8 minutes after the study started and before its first round was finished.

## Known limits

- One small AI, one kind of task and 14 steps. We want to repeat the main test with a second small AI.
- An AI wrote most of the steps, and some already hold good ideas, such as "run it and try again". Evolution only puts them together.
- The learning bugs are short. Since 27 December, before the full study, each has 12 checks. In three of them (grids-3, grids-4, lists-4), the original mistake fails only one or two of those.
- Nobody has tried the 20 secret bugs with the small AI, so their difficulty is a guess. They were also written in a chat that had read the list of steps, though none was chosen to suit or hurt a step.

## Who made this

Directed by Danish and Aarav. An AI helped to write the code and the text. The rules for judging the results were written before the study started, in [the plan](https://github.com/danu-bhallu/rewind-evolution/blob/main/players/RESEARCH-PLAN.md).
