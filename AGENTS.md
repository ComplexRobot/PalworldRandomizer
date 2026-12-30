# Agent rules

- One change is one branch `agent/<name>` and one pull request against the default branch. It lands as a single commit
    under its first commit's message.
- Run no tests locally. The checks run on the pull request from `.github/workflows/tests.yml`. Each check's script is in
    `.github/checks/`, and new checks go there. A step with more than one line of script gets its own file.
- GitHub gives the account five Macs at once, which all pull requests share. A run may ask for no more than four, as
    `.github/checks/macos_jobs.py` checks. Run a test on a Mac only when it needs macOS or Safari. The desktop app needs
    a Mac with an Apple chip, and Safari one with an Intel chip.
- Test new behavior in a test of the logic: a `*.test.ts` or `*.test.tsx` file beside the code in
    `PalworldRandomizer.DomRenderer`, or `.github/checks/csharp-tests/`. A test in a browser or in the real app needs a
    comment that says why a test of the logic cannot show the fault. The tests in headless Chromium are the
    `browser_*.py` files in `.github/checks/`. Those of the real app and in Safari are in
    `.github/checks/real-app-tests/`, and those in the other real browsers in `.github/checks/platform-tests/`.
- Spread window sizes, themes and languages over the tests, and do not repeat a test for each of them.
- Every test runs on every change. In `.github/workflows/tests.yml`, start the name of a step that only gets the machine
    ready with `Prepare: `, put it before the first test of its job, and give the step and the job a time limit. When
    such a step fails or the machine dies, the job starts again by itself.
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
