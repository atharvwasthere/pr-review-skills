# pr-review-with-proof

Two agent skills, `review-backend` and `review-frontend`, that review a pull request for defects that would reach production. Every finding needs a place in the code, a concrete failure scenario and the rule it breaks. Nothing is posted until you say so.

- **Backend:** Node/Express, MongoDB/Mongoose, ClickHouse, Elasticsearch, queues, scripts and migrations.
- **Frontend:** React, TypeScript, RTK Query, data grids, forms, Playwright tests.

## How a review runs

1. Pin the commit, work out what the PR is for, and read any twin PR that ships with it.
2. List every changed hunk. Each one ends as checked, or as not checked with a reason.
3. Ask each hunk the questions its content triggers, fetching a fact before each answer.
4. Walk real user flows, then check ordering, bug classes, omissions and downstream readers.
5. Drop anything without a failure scenario.
6. Have an independent checker try to disprove every finding that is left.
7. Show you the draft. Post only on your go-ahead, in one review.
8. After the author replies, read the fixes, not just the replies, and look for new bugs in them.

## Install

```bash
npx skills add atharvwasthere/pr-review-with-proof
```

Or copy the folders by hand. For Claude Code:

```bash
cp -R skills/review-backend skills/review-frontend ~/.claude/skills/
```

Then ask: "review PR 123". Each skill folder is self-contained. Python 3 and git are needed; `gh` is needed to read and post GitHub reviews.

## Make it yours

House rules, helper names and system facts go in a `.review/` folder in your own repo, not here. Start from [examples/overlay-bookshop](examples/overlay-bookshop).

## Layout

| Folder | What it holds |
|---|---|
| `core/` | The method, shared by both skills. Edit here, then run `scripts/sync-core.sh`. |
| `skills/` | The two skills, with one file per bug class. |
| `scripts/` | Hunk list, sharding, coverage check, core sync. |
| `examples/` | An invented overlay to copy. |
| `evals/seeded/` | Invented PRs for a smoke test. |
| `docs/LESSONS.md` | What we tried, what failed, and why the method looks like this. |

## License

[MIT](LICENSE)
