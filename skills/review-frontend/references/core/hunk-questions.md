# Per-hunk questions (step 3)

A hunk being read does not mean its trap was seen. Each question below is paired with a **fact the reviewer must fetch before answering**. An answer cites where the fact came from (`file:line`, library source, a command's output) or says `unknown`. An `unknown` that matters (you can name the trigger, the wrong result and the lookup) becomes a **Question** finding carrying the lookup that settles it. It is never a silent "probably fine".

## When a question runs

Each hunk's content decides which questions run. A hunk can trigger several. A hunk that triggers none needs no answers.

| # | Trigger in the hunk | Question | Fact to fetch first |
|---|---|---|---|
| Q1 | reads external input: a request field, a CLI or job option, a UI event, a callback argument, a query result, a stored field | What values can the producer actually send here: `null`, `undefined`, `''`, `[]`, whitespace, `0`, a wrong type, a missing key? Does this code handle each one, and do defaults (`= x`, `??`, `\|\|`) apply to the values that really arrive? | The producer: the caller, the UI handler (including clear/reset events), the CLI runner's option parsing, the validator, the schema setters |
| Q2 | a value crosses a boundary: another module, the client/server line, storage, a unit-bearing name (`*_rate`, `*_id`, `*_ms`, `date`, `qty`) | Is the value the same kind of thing on both sides: an id or an amount, a percent or a fraction, a unit (km/hours, MT/kg), a local day or a UTC day? | Where the value is defined or written, and what the other end assumes |
| Q3 | arithmetic on money, quantity, rates or dates | Where in the chain does rounding happen, and does an intermediate get rounded before it's multiplied? Is any raw float or unrounded aggregate exposed to users or stored? | The body of the math helper actually called, and its rounding precision |
| Q4 | adds or changes a field, default, schema, validator, enum value or response shape | Who else reads or writes this field or document (other writers, validators, round-trip clients, sinks, released apps), and will any of them reject it, drop it or exceed a limit? | Grep for other writers and readers; the validators on every write path; sink limits ([downstream.md](downstream.md)) |
| Q5 | module top-level code, a new `require`/`import` with side effects, a new script entry point | What runs at load time, and in what order? Is anything used before the environment, config or connection it needs exists? | The import/require order and what each module does on load; the runner's bootstrap |
| Q6 | adds a new read or write path: route, query, export, job, resolver | Does it scope data (tenant, project membership, permission, soft-delete) like its strictest sibling? | The sibling table: list the comparable paths and the guards each one applies ([omissions.md](omissions.md)) |
| Q7 | a test file changes or is added | Would this test still pass if the code under test were wrong? | Break the code under test (or name the exact mutation) and say whether the test turns red |

## Rules
- **A finding does not close the pattern.** Search for every other site of the same mechanism before writing it up, and list them all in one finding.
- **A finding does not close a hunk.** Every triggered question is answered even after one finding.
- **Prefer the fact to the guess.** If fetching the fact costs too much, the answer is `unknown`. Decide whether it matters, and if so raise a Question carrying the lookup.
- **Answers are recorded in the ledger** (`questions` on each hunk entry):
  `{"q":"Q1","answer":"...","evidence":"file:line | unknown","finding":<index or null>}`
- **Q5 and Q7 often need execution** (a parse, a module load, a test run). When the skill can't run them, record `unknown`, and raise a Question if the risk is real.
- **Each question describes a general class.** Never add a question that only fits one known bug.
