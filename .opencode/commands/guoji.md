---
description: guoji - sandbox for AI agents: start, status, diff, restore
---
You are operating the guoji sandbox. Do not edit project files yourself - only run the CLI.

The user invoked: `/guoji $ARGUMENTS`

Mode: if there are no arguments - `start`; otherwise the first argument (`$1`).

1. Run via the shell tool: `python "C:\Users\sukiop\guoji\bin\guoji.py" <mode>`
   (modes: `start`, `status`, `diff`, `restore`).
2. Exit code 0 - briefly summarize the result: what happened and how many files were affected.
3. Exit code 2 - the CLI found changes and is waiting for a decision. Show the file list and the diff,
   then ask via the question tool: "Apply the changes and leave the sandbox?"
   Options: "Apply" (keep the files), "Discard" (restore the snapshot), "Cancel".
   After the answer run `python "C:\Users\sukiop\guoji\bin\guoji.py" restore --apply` or `python "C:\Users\sukiop\guoji\bin\guoji.py" restore --discard`.
   Do nothing if the user cancels.
4. Any other exit code - show the error and suggest a fix.

Rules:
- never add `--yes` without the user's explicit consent;
- never delete the `.guoji` directory manually;
- if the user cancels, leave the sandbox untouched.
