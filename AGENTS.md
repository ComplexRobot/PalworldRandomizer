# Agent rules

- One change is one branch `agent/<name>` and one pull request against the default branch. It lands as a single commit under its first commit's message.
- Run no tests locally. The checks run on the pull request from `.github/workflows/tests.yml`; each check's script is in `.github/checks/`, and new checks go there. A step with more than one line of script gets its own file.
- Do not land your own pull request or ask the owner. A separate landing agent lands it once the run is green.
- Reference an issue as `Part of #N.`, with no closing keyword.
- Every member gets a documentation comment, private ones too. The build only flags public ones.
- A comment states only what the code does. Read the code before writing it.
- Never loosen or exempt a check to get a green run.
- Never force push or amend a pushed commit. Fix with a new commit on the same branch.
- Keep each file's line endings and byte order mark as they are.
