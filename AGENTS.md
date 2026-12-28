# Agent rules

- One change is one branch `agent/<name>` and one pull request against the default branch. It lands as a single commit
    under its first commit's message.
- Run no tests locally. The checks run on the pull request from `.github/workflows/tests.yml`, those in Safari on an
    Intel Mac included, and those of the desktop app on macOS from `.github/workflows/mac-tests.yml`. Each check's
    script is in `.github/checks/`, and new checks go there. A step with more than one line of script gets its own file.
- Do not land your own pull request or ask the owner. A separate landing agent lands it once its exact head has a green
    Tests run and the status `Checks on macOS` as `success`, which `share-macs.yml` gives it and the Tests run does not.
- Reference an issue as `Part of #N.`, with no closing keyword.
- Before writing code, read `CODING_STANDARDS.md`.
- A comment states only what the code does or why it does it. Read the code before writing it.
- Never loosen or exempt a check to get a green run.
- Never force push or amend a pushed commit. Fix with a new commit on the same branch.
