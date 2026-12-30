# Agent rules

- One change is one branch `agent/<name>` and one pull request against the default branch. It lands as a single commit
    under its first commit's message.
- Run no tests locally. The checks run on the pull request from `.github/workflows/tests.yml`, those in Safari on an
    Intel Mac included, and those of the desktop app on macOS from `.github/workflows/mac-tests.yml`. Each check's
    script is in `.github/checks/`, and new checks go there. A step with more than one line of script gets its own file.
- When no line with a leading `/` in `.github/checks/TestGroups.gitattributes` covers a new file, add a line that names
    each group of tests that uses the file, or `only-text-checks` if none does. When a test starts to use a file, read
    the top of `TestGroups.gitattributes`, and give the file the test's group.
- Do not land your own pull request or ask the owner. A separate landing agent lands it.
- Reference an issue as `Part of #N.`, with no closing keyword.
- Give each bug and each feature request that you file one `priority:` label, by the descriptions of the labels. An
    issue about tests or coding standards is always `priority: urgent`.
- Give each bug one `severity:` label as well, or `internal` in its place. The main jobs that the descriptions name are
    loading game files, choosing settings, running the randomizer, and saving or restoring its files. Between two
    severities, take the higher one.
- Work on open bugs and feature requests in the order of their priority. Leave a priority that the owner chose as it is.
- Before writing code, read `CODING_STANDARDS.md`.
- A comment states only what the code does or why it does it. Read the code before writing it.
- Never loosen or exempt a check to get a green run.
- Never force push or amend a pushed commit. Fix with a new commit on the same branch.
