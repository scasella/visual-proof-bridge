---
name: check-this-code
description: >-
  Check whether a piece of code keeps a promise its owner states in plain words, and leave
  a check they can run again. Use when the user invokes /check-this-code, or asks "can I
  rely on this code?", "check this before I ship it" or "does this really do what I said?"
  about a limiter, lock, cache, schedule, queue, booking, balance or anything else where
  order, timing or repeated use matters. Do not trigger on proofs, formulas or systems
  theory (use astra-math-compiler), on style or readability reviews, or on whole-repository
  audits.
---

# Check this code

I'm about to rely on this code. Check that it keeps the promise I describe below.

1. **Test it the way it will really be used.** Single calls aren't enough. Run long sequences, feed its own results back in, and include exact limits, ties, refusals, failures and long gaps.
2. **Hold it to my exact words, all the way through.** Don't soften "always" into "when possible". If something the promise needs is missing, find out who lost it. Code that threw away or forgot something it needed later has broken the promise.
3. **Compare it with a second version** that you write separately from my words, as simple as you can make it. Don't copy my code's approach, and don't trust its comments or its tests: they are part of what you're checking.
4. **If you find nothing, break the code on purpose** in a couple of places and make sure your check notices.
5. **If something breaks,** cut it down to the fewest steps that still go wrong, fix it with the smallest change that works, and run the same check on the fix.

Do all of this in one reply. If my words could mean two things, take the more natural one and tell me. Write in plain words, and stay under 300 words, not counting code:

- **Can I rely on it?** Yes or no, and why.
- **How it breaks:** the exact steps, what happened, and what should have happened.
- **What you assumed,** most doubtful first.
- **The fix.** If nothing is wrong, leave my code alone.
- **The check:** one script I can run again, and the command.
- **What you didn't check.**

If you can't run code here, say so in your first line, and never report a result you haven't seen.
