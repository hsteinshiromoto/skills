---
name: "handover"
description: "Hand this session over to the next one. Fill the handover template and write it into the repository. Use when the user asks for a handover or a handoff, when the quit rule calls for one, or when the handover hook reports that the context window is nearly full."
---

Write a handover file so that the next session can continue this work without the transcript.

The handover holds the volatile state of the session: where you stopped and what comes next. It is ignored by git and it is thrown away. The journal holds the durable account of what changed and why, and it is committed. Do not write the same thing twice.

Do the following:

1. Find the project root. Start at the working directory and walk up at most eight levels for a directory that holds `.git` or `.claude`. If neither is found, use the working directory. This is the same rule the hook uses, so the hook and the skill never disagree about where the file belongs.
2. Read the session id from the `CLAUDE_CODE_SESSION_ID` environment variable. If it is empty, tell the user and stop.
3. Read the template at `Handover.md`, beside this file. If it is absent, say which file is missing and stop. Do not invent headings. Keep every heading, keep them in the order the template gives, and do not add, rename or drop one. The template is the contract.
4. Prepare `<project root>/.claude/handovers/`:
   - Create the directory if it does not exist.
   - Delete every file in it that was last modified more than 30 days ago. Nothing else reaps these files.
   - If `<session id>-handover.md` already exists, read it first. The hook can call this skill once when the context fills and the quit rule calls it again at the end, and by the second run a compaction may have taken the detail away. Carry forward anything the old file holds that you can no longer see, then overwrite the file with the merged result.
5. Write `<project root>/.claude/handovers/<session id>-handover.md` and fill each section:
   - **What Is the Goal**: the request the user made, in your own words.
   - **Where Things Stand**: what is done, what is in progress, and what has not started.
   - **Files Involved**: the absolute path of each file, and one line on why it matters.
   - **What Changed**: the commits you made this session, each by short SHA and subject, and the output of `git status --short` for work not yet committed. Do not run `git diff --stat` against the start of the session: nothing records that commit, and a session that has already committed shows an empty diff. If the repository holds a journal entry for today, name the entry and the heading and leave the detail there.
   - **What Failed and Why**: each failure with the command you ran and the error it printed, and each approach you ruled out. If nothing failed, write that nothing failed. Do not pad the section.
   - **Next Step**: one action the next session can start with.
6. Print the path of the file you wrote.

Write the file in prose, not in note form. Use the `ste_writing` skill. Write each paragraph on one line and let the reader's editor wrap it.
