# Does “Check this code” beat just asking?

Mostly, no. We gave fresh AIs ordinary requests about small programs with a hidden bug. Some got only the request, ending “Can you check it before I ship it?” Others got the same request with one of our prompts.

- **The plain request caught 89 of 91 bugs.** That left almost nothing for a prompt to add.
- **Both misses were the same bug:** a backup clean-up that deletes, night by night, the older backups it will need later. The plain request caught it 4 times in 6. Our old prompt caught it 5 times in 6, and its miss was a reply that stopped to ask a question without checking anything. That gap is small enough to be luck.
- **On every other bug, the plain request and all of our prompts caught everything.** So did asking for property-based tests.
- **The old prompt cost more for that.** Its replies were nearly twice as long and, when the AI could run code, took two to five times as long to arrive.
- **None of the requests broke working code.** Five of the programs have no bug, and every answer left them working.

So we rewrote the prompt, from about 1,600 words to about 300.

## What the new prompt does add

| On the same five programs, with the small AI | Plain request | New prompt |
|---|---|---|
| Left a check you can run again | 15 of 20 | 20 of 20 |
| Said what it had not checked | 1 of 20 | 20 of 20 |

That is the honest reason to use it: not more bugs found, but something to keep and a clear edge to the claim. Its replies were shorter than the plain ones, but took two to three times as long to arrive.

## Side by side

Each line compares one request with the plain one **on the same programs**, with the same AI.

| Request | AI | Bugs caught | Plain request, same programs | Good code left working | Words to read (plain) | Seconds to wait (plain) |
|---|---|---|---|---|---|---|
| The old prompt | small | 25 of 26 | 24 of 26 | 2 of 2 | 787 (458) | 118 (46) |
| First rewrite (long) | small | 10 of 11 | 10 of 12 | 1 of 1 | 1032 (517) | 386 (59) |
| Second rewrite (short) | small | 18 of 20 | 18 of 20 | 1 of 1 | 374 (457) | 162 (49) |
| **The prompt in use now** | small | 18 of 18 | 16 of 18 | 2 of 2 | 339 (503) | 149 (60) |
| “Write property-based tests” | small | 14 of 14 | 14 of 14 | 1 of 1 | 580 (396) | 111 (45) |
| The old prompt | strong | 7 of 7 | 7 of 7 | 1 of 1 | 975 (490) | 184 (40) |
| Second rewrite (short) | strong | 4 of 4 | 4 of 4 | none tried | 804 (366) | 319 (41) |
| The old prompt | small, chat only | 4 of 4 | 2 of 2 | none tried | 772 (323) | 47 (32) |
| Second rewrite (short) | small, chat only | 4 of 4 | 2 of 2 | none tried | 672 (323) | 46 (32) |

“Small” and “strong” are a small, fast model and a large one from the same family. “Chat only” means the AI could read and write but not run anything. Waiting times are rough: many runs shared one machine.

## Writing it from the promise

We also gave the small AI only the promise, the outline and the tests for 14 of the programs, and asked it to write the code. 13 of 14 came out right the first time. The other one split a budget in whole units and said so. Stating the promise clearly seems to do most of the work, with or without our prompt.

## How it was done

1. **37 small programs**, 10 to 90 lines: limits, bookings, backups, billing, caches, rotas. Each comes with one or two plain sentences saying what must always be true, and tests that pass. 32 break the promise in a way those tests miss. 5 are fine.
2. **One fresh AI per request.** It got the message, a folder to work in and a place to save its answer. It was not told that this was a trial, though the folder’s path had `eval` in it, which is a small hint. The extra instructions were the same for every request.
3. **A hidden grader** ran each fix through long, awkward use. “Caught” means that the fixed program kept the promise. We read every answer that the grader failed. We changed two to “caught” because the reply had found the bug: one left the choice to the owner, one needed an extra argument. Without those two, the plain request scores 87 of 91.

## How we changed the prompt

1. A first rewrite was more thorough and no better. It missed the backup bug once in 5 and was even longer.
2. A second, short rewrite was easy to read, but missed the backup bug 2 times in 6. In both, the AI had written a check that quietly softened “we must **always** have one” to “keep one if there is one”, so it excused the code for losing it.
3. The prompt in use now adds one rule against that. It caught the backup bug 6 times in 6. It also caught 12 of 12 on three programs written afterwards with the same kind of flaw, but so did the plain request.

## What this does not show

- **We wrote both the programs and the prompts**, and only tried one family of AI, inside one coding assistant that already pushes it to test its work. The programs are short, complete and clearly described. Real code is longer and messier, and nobody has written its promise down. A prompt might matter more there, or less. We don't know.
- **The last rule was written after seeing the backup bug**, so those 6 out of 6 are not an independent test.
- **The new wording was tried only with the small AI**, on 5 programs. Property-based tests were not tried on the backup bug.
- **Only “Check this code” was tested.** The prompts for math, for things that move and for blind spots have not been tested this way. We did take one fix across: the math and movement prompts no longer invite the AI to stop and wait before doing any work.

## Check it yourself

```bash
python3 verify/prompt_trial/trial.py                  # every program behaves as described, and the table matches results.csv
python3 verify/prompt_trial/trial.py regrade          # grade all the saved answers again
python3 verify/prompt_trial/trial.py message vip new  # exactly what an AI was sent
```

`tasks.py` has the programs, their graders and known fixes. `results.csv` has one line per answer, and `answers.json` the code each one gave back. `old_prompt.md`, `draft_1_long.md` and `draft_2_short.md` are the earlier wordings.
