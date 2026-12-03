---
name: "handover"
description: "Hand this session over to the next one. Fill the handover template and write it into the repository. Use when the user asks for a handover or a handoff, when the quit rule calls for one, or when a detached writer is told to run this skill at the end of a session or before a compaction."
---
Write a handover file so that the next session can continue this work without the transcript.

The handover holds the volatile state of the session: where you stopped and what comes next. It is ignored by git and it is thrown away. The journal holds the durable account of what changed and why, and it is committed. Do not write the same thing twice.

## Two ways in, and they differ only at the start

`handover.sh` runs on `SessionEnd` and on `PreCompact`. It hands you a session id, a project root and a filtered transcript, because a detached writer has no working directory to walk up from and no session of its own to read. Use the values it gave you and go straight to step 3.

A person who types `/handover` gives you none of that. Then do steps 1 and 2 yourself.

1. Find the project root. Start at the working directory and walk up at most eight levels for a directory that holds `.git` or `.claude`. If neither is found, use the working directory. This is the same rule `handover.sh` uses, so the hook and the skill never disagree about where the file belongs.
2. Read the session id from the `CLAUDE_CODE_SESSION_ID` environment variable. If it is empty, tell the user and stop.

## Then, either way

3. Read the template at `Handover.md`, beside this file. If it is absent, say which file is missing and stop. Do not invent headings. Keep every heading, keep them in the order the template gives, and do not add, rename or drop one. The template is the contract.

4. Read the material you are summarising.
   - Given a filtered transcript, read it in chunks of 350 lines with `offset` and `limit`, from the first line to the last. **A single `Read` is capped at 25,000 tokens**, measured on 2026-12-03, so a larger chunk is refused outright and a whole file of any size is refused. Do not count the lines with Bash instead of reading them. A line count satisfies nobody: the content is the point, and two writers that took the shortcut returned "complete" having read nothing.
   - Lines begin with `USER:`, `CLAUDE:`, `TOOL:` or `ERROR:`. `TOOL:` is one line per call, naming the tool and its target, which is what `Files Involved` and `What Changed` are built from. `ERROR:` is a failed tool result, capped, and it is where `What Failed and Why` comes from.
   - If you were told the transcript was truncated, the oldest part of the session is not in front of you. Say so in `Where Things Stand`, and lean on step 5.
   - Typing `/handover` yourself, you have the live conversation instead and need none of this.

5. Merge with what is already there, and this step is mandatory rather than a courtesy.
   - Given a previous handover, read it and **treat it as the record of everything outside what you can see now**. A `PreCompact` writer and a `SessionEnd` writer share one filename, and a truncated transcript shows you only the tail, so that file is the only account of the start of the session. Carry forward everything it holds that your own reading does not cover. Losing the head of a long session to a tail-read is the failure this step exists to prevent.
   - Told `Previous handover: none`, there is nothing to merge.
   - Typing `/handover` yourself, look for `<project root>/.claude/handovers/<session id>-handover.md` and read it if it exists.

6. Write the handover and fill each section:
   - **What Is the Goal**: the request the user made, in your own words.
   - **Where Things Stand**: what is done, what is in progress, and what has not started.
   - **Files Involved**: the absolute path of each file, and one line on why it matters.
   - **What Changed**: the commits made this session, each by short SHA and subject, and the output of `git status --short` for work not yet committed. Do not run `git diff --stat` against the start of the session: nothing records that commit, and a session that has already committed shows an empty diff. If the repository holds a journal entry for today, name the entry and the heading and leave the detail there.
   - **What Failed and Why**: each failure with the command that ran and the error it printed, and each approach that was ruled out. If nothing failed, write that nothing failed. Do not pad the section.
   - **Next Step**: one action the next session can start with.

7. Print the path of the file you wrote.

## Where the file goes

Given a `Write the handover to:` path, write there and nowhere else.

**Nothing may write under `<project root>/.claude/` from a hook-driven session.** Claude Code refuses it — `Write` and `cat >` were both denied on 2026-12-03, while `mkdir` and `Read` went through — because that directory holds `settings.json` and the hook definitions. `handover.sh` therefore creates the directory, reaps the files older than 30 days, and moves your finished file to `<project root>/.claude/handovers/<session id>-handover.md` once you exit. Do not try to put it there yourself, and do not route the write through Bash to get around the refusal.

Typing `/handover` yourself, you are in an interactive session, so write straight to `<project root>/.claude/handovers/<session id>-handover.md`, creating the directory and reaping files older than 30 days first. Approve the write when asked.

## Running git

A detached writer is in a scratch directory, not in the project. Run every git command as `git -C <project root> <args>`. A bare `git status` there reports on an empty temporary directory and `What Changed` comes back empty, which reads exactly like a session that changed nothing.

## Writing

Write the file in prose, not in note form. Use the `ste_writing` skill. Write each paragraph on one line and let the reader's editor wrap it.
