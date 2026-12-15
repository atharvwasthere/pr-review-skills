# Lessons: why the method looks like this

Each entry is a choice, what it replaced, and the reason. All examples are invented.

## Finding bugs

**A list of every hunk, not "review the PR".** A reviewer asked to read a large diff skips parts and does not say so. With the list, every hunk is either checked or reported as not checked.

**A fact before an answer.** Reading a line is not the same as seeing its trap. The per-hunk questions make the reviewer look up who sends a value, or which unit it is in, before answering. When we tested it on its own, it added catches without adding false ones, so it stayed.

**Cut what does not earn its cost.** Another add-on pass sounded just as sensible and caught nothing new on clean cases. Its one catch was on a case it had been designed from. It was removed.

**List every place the same flaw occurs.** Reviewers often find a pattern in one file and miss its copy in the next. Search for the mechanism before writing it up, and post one comment with all the places.

**Look for what is no longer there.** A search by current content misses records that removed the item. Example: "close all change requests that involve this show" misses the request that dropped the show.

## Not being wrong

**A separate checker for every finding.** Authors of findings defend them. A checker who cannot see where a claim came from removes false ones, and also settles questions the first reviewer left open.

**Start from a user action.** The most serious label needs a path from a real click or job to the damage, passing each guard on the way. Many convincing claims end at a guard nobody looked at.

**Small races get small labels.** If it takes two people on one record within a few milliseconds, and the next action repairs it, it is a follow-up at most. If it quietly doubles a payment, it is a bug.

**Look at the twin PR the way each caller does.** "This route does not exist" was wrong when the twin PR added it, and half right when one screen used GET and another used POST. Check per caller.

**Check the law on the web.** Code cannot tell you what a tax rule says, and memory is out of date. Look it up before posting.

## Being useful

**Do not ask for silly tests.** "Assert that the timeout is 6 hours" repeats a constant. Ask for a test only when you can name the input and the outcome a user would see.

**Short does not mean fewer.** Cut words, not findings. If something is left out, say so in the draft. Dropping items quietly makes the reader think the review found less than it did.

**A question with its lookup is worth posting.** If the answer depends on live data, include the one query that settles it.

**Say what not to worry about.** Being told that a risk is theoretical saves the author more time than one more warning.

## After the review

**Read the fix, not the reply.** "Fixed" is a claim. Most are true; some close one case and open the next one.

**Fixes create bugs, including fixes we suggested.** Example: we ask that locked months not be changed. The fix skips them. Now nothing marks them when they are unlocked.

**Resolve only what you verified.** Leave half-fixed and agreed-but-open threads open.

## Measuring

**Judge on bugs that escaped, not on comments that sounded right.** Trace real fixes back to the PR that introduced them, and ask whether the review would have caught them.

**Keep cases the design never saw.** A check tested on the bug that inspired it always passes.

**Expect to miss a lot.** In our own tests, most known escaped bugs were still missed by every version. The skill is a second pair of eyes, not a gate to rely on alone.
