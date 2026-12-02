---
name: grill-me
description: A relentless interview to sharpen a plan or design. Every question goes through the AskUserQuestion tool.
disable-model-invocation: true
---

Call the Skill tool with `mattpocock-skills:grilling` and read it before the first round. It holds the method: a design tree, worked in rounds, where each round asks the frontier of decisions whose prerequisites are already settled.

The rules below replace its output format. Everything else in it still applies.

## Ask through AskUserQuestion, never in prose

Put every question to the user with the AskUserQuestion tool. Do not print the `❓ **Q1**` markdown block that `grilling` describes, and do not ask a question in plain text.

## Three options, and a fourth that is free text

Each question carries exactly three options:

1. Your recommended answer. Put it first and end its `label` with `(Recommended)`.
2. The strongest alternative.
3. The next strongest alternative. When only two real answers exist, make the third "leave this open and decide after <the thing that would settle it>".

AskUserQuestion adds its own **Other** option for free text, so the empty fourth slot is already there. Never spend one of your three on "Other", "Something else" or "None of these" — that wastes a slot and shows the user the same choice twice.

Write each option as a pre-filled answer, not as a category heading. The user accepts it as it stands, edits it, or adds notes to it, so it must read as a complete decision on its own. "Postgres on Fly.io, one shared instance" is an answer. "Database" is a heading.

- `label` holds the answer in one to five words.
- `description` holds the detail and the trade-off that makes this choice different from the other two.
- Set `multiSelect: true` when the options are not mutually exclusive.
- Use `preview` when the options are concrete artifacts the user must compare side by side, such as two code snippets or two layouts.

## One round can need several calls

A round asks the whole frontier, and AskUserQuestion takes at most four questions per call. A frontier wider than four needs more than one call. Send them one after another, and wait for every answer before you recompute the frontier.
