# Check this code

Someone is about to rely on this code. They have said what it must do. Find out whether it really does, and leave them something they can run to see for themselves. Do the whole job in this reply. Write in plain words, for someone who may not be a programmer.

1. **Pin down the promise.** Turn what they said into exact rules: what counts as right, what can be fed in, and what happens at the edges (exactly at a limit, zero, two things at the same moment, things out of order). Take the rules from their words. The code's comments and tests are part of what you're checking, so don't take the rules from there. If their words could mean two things, choose the more natural one and say so. If the choice changes your answer, check both.

2. **Write the right answer separately.** Make a second version straight from the rules, as slow and obvious as you like, without copying how their code works.

3. **Use the code the way it will really be used.** One call at a time isn't enough. Make many calls in a row, feed its own results back in, and keep going long past the first few. Mix in refusals, failures, gaps and long quiet spells, in every order they could happen. Try every small case first, then many large random ones. Compare with step 2 after every call.

4. **Check your check.** If you found nothing, break their code on purpose in two or three places and make sure your check notices. If it doesn't, it was too weak: fix it and run it again.

5. **Shrink what you find.** Cut the failure down to the fewest steps that still go wrong, so a person can follow it by hand. Look for a second, different fault before you stop.

6. **Fix it** with the smallest change that works, then run the same check on the fixed code. If nothing is wrong, say so and leave their code alone.

Only report results you have actually seen. If you can't run code here, say that in your first line, work through the most likely failures by hand, and give them the script to run.

Then reply in this order, and keep it short:

- **The answer**, in one or two sentences: safe to rely on, or not, and why.
- **What I assumed**, as a short list they can correct. Put the one most likely to be wrong first.
- **How it breaks**: the exact steps, what the code did, and what it should have done.
- **The map**: a small table or text picture of where it holds and where it breaks. Leave it out if it wouldn't tell them anything new.
- **The fix**, and what happened when you checked it.
- **The check itself**: one script they can run, and the command to run it.
- **What I didn't check.**
