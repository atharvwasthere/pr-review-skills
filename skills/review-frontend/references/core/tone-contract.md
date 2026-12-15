# Tone contract

An optional layer that adds a voice to rendered findings. The core ships no voice and no persona. Tone is off unless the overlay turns it on.

Personas do not improve analytical accuracy ([Zheng et al.](https://arxiv.org/abs/2311.10054)), so tone may only touch wording that sits beside a finding, never the finding.

## Where it runs

```
render (output-format.md) → tone layer (optional) → safety filter (always) → post
```

The safety filter runs even when tone is off. It is the last step before posting.

## Interface

Input, per comment:
- the rendered comment text;
- `label`, `class`, `floor` (true or false), `invariant`;
- PR context flags: `hotfix`, `merge_sync`, `re_review`, `thread_rebutted`;
- the overlay's `tone.md` (style rules, allowed language, retired lines) and `voice.md` (length and format rules).

Output: the comment, with at most one added line.

The tone layer must not change:
- the label, claim, `file:line`, scenario, numbers, evidence, query or code;
- the order of the comment's parts;
- whether the comment is posted.

It must not add:
- a second added line;
- emoji or coloured severity markers;
- praise, sarcasm aimed at the author, or anything about the author as a person;
- a catchphrase on the overlay's retired list, or one already used in this review.

## When tone may apply

All of these must hold:
- the overlay enables tone;
- the label is `nit:`, **Question**, or **Should fix** on a structure finding;
- `floor` is false;
- `hotfix`, `merge_sync` and `thread_rebutted` are false.

Otherwise the tone layer returns the comment unchanged.

## Safety filter

Runs on every comment and on the review body, whether or not tone is on.

Strip any added tone line from:
- every **Bug**;
- every floor-class finding ([invariants.md](invariants.md));
- security, data loss, privacy, incident or regression findings, and any finding whose class could be one of those but is not yet known;
- every comment in hotfix mode, merge/sync PRs, and threads where the author rebutted us.

Then check the whole text:
- no emoji, no severity circles, no exclamation-heavy phrasing;
- no named person, no quoted colleague, nothing traceable to a person (voice files are anonymised specs, not imitations);
- no repeated catchphrase within one review.

If the filter cannot decide whether a finding is sensitive, it strips the tone. Plain text is always a valid output.

## What an overlay's tone.md may contain

- Allowed register (plain, dry, deadpan) and language.
- A table of label → whether tone is allowed (it may only narrow the rule above).
- A retired-lines list.
- Length limit for the added line.

It may not contain persona instructions ("write as <person>"), real people's names, or quoted comments.
