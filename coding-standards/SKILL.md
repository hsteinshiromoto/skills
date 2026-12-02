---
name: "coding-standards"
description: "The user's coding conventions: Unix philosophy, implementation style, Python rules, and git branch naming. Use when writing, modifying or reviewing code, or when creating a branch or a .gitignore."
---

# Coding standards

## Unix philosophy

- Write each program, module and function to do one thing well.
- Design components that compose. The output of one component must be usable as the input of another.
- Use plain text for data and configuration. Text is the universal interface.
- Make tools scriptable. Do not build captive user interfaces.
- Follow the rule of silence: print nothing when there is nothing surprising to report.
- Fail loudly. When a program fails, stop early and show a clear error message.
- Build a small working version first. Improve it in small steps.
- Choose simplicity over cleverness. Add complexity only when measurements prove the need.

## Implementation

- Prefer functional programming over object oriented programming.
- Prefer readable implementation over abstract logic.
- Each function is responsible for one task.
- Implement minimal code: 20% of the code should handle 80% of the requirements. Do not cater for edge cases that are not validation at a trust boundary, error handling that prevents data loss, or security.
- Use standard libraries.
- Prefer orchestration over inheritance.
- Use test-driven development: write the test first, then the code.
- Code comments explain WHY, not WHAT.
- If a `Makefile` or a `Justfile` exists, use its targets to run code unless a different command is necessary.
- When the implementation is finished, run `/sanity-check`.

## Python

- All Python projects use the `uv` package manager, and every Python command is prefixed with `uv run`.
- New packages go into the `dev` group first. Only a human moves a package into the production group.
- Every function has a Google-format docstring with an example.
- Use type hints on arguments and returns.
- Document classes with a docstring explaining purpose and attributes.
- Handle exceptions with specific error types, for example `FileNotFoundError`.
- PEP 8 is enforced by `ruff` in a PostToolUse hook on every `.py` write, so a rejected write means the gate failed: fix the file rather than re-sending the same content.

## Git

- Base a new `.gitignore` on `https://raw.githubusercontent.com/hsteinshiromoto/ignore/refs/heads/main/.gitignore`.
- Before creating a branch, ask with AskUserQuestion and offer: a JIRA-based name (`feature/AA-XYZ`, `bugfix/LEAD-MNP`), a work-description slug (`feature/work_description_slug`), and the tool's own free-text slot.
- Branching model varies by repository: some use git flow, some have branches per deployment environment (`dev02`, `qa`, `uat`, `prod`), some use trunk-based development. Read the repository's `README.md` and its git history before assuming.
