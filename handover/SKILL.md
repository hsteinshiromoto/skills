---
name: "handover"
description: "Hand this session over to the next one. Fill the handover template and write it to the repository. Use at the end of a session, or when the user asks to hand over, wrap up or prepare a handoff."
---

Write a handover file so that the next session can continue this work without the transcript.

Do the following:

1. Find the repository root with `git rev-parse --show-toplevel`. If the working directory is not inside a git repository, tell the user and stop. Do not write the file anywhere else.
2. Read the session id from the `CLAUDE_CODE_SESSION_ID` environment variable. If it is empty, tell the user and stop.
3. Read the template at `~/dotfiles/.claude/templates/Handover.md`. Keep every heading, and keep the headings in the order the template gives. Do not add a heading, do not rename one, and do not drop one. The template is the contract.
4. Write the file to `<repository root>/.claude/handovers/<session id>-handover.md`. Create the directory if it does not exist. If the file already exists, overwrite it: one file holds the current state of this session.
5. Fill each section from this session:
   - **What Is the Goal**: the request the user made, in your own words.
   - **Where Things Stand**: what is done, what is in progress, and what has not started.
   - **Files Involved**: the absolute path of each file, and one line on why it matters.
   - **What Changed**: the edits you made, with the output of `git diff --stat` against the commit the session started from.
   - **What Failed and Why**: each failure with the command you ran and the error it printed, and each approach you ruled out. If nothing failed, write that nothing failed. Do not pad the section.
   - **Next Step**: one action the next session can start with.
6. Print the path of the file you wrote.

Write the file in prose, not in note form. Use the `ste_writing` skill. Write each paragraph on one line and let the reader's editor wrap it.
