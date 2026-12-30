// Usage: node .github/checks/logic-tests/TypeScriptTests.ts, after the installation of the npm packages of
// PalworldRandomizer.DomRenderer. Runs the TypeScript tests of the app, and fails when one does not pass.
import { execFileSync } from "node:child_process";
import { mkdtempSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import Path from "node:path";
import { FailedTests } from "./FailedTests.ts";
import type { IFileFailures } from "./IFileFailures.ts";
import { ReadFileResults } from "./ReadFileResults.ts";
import { ReportLogic } from "./ReportLogic.ts";
import { RetryFailed } from "./RetryFailed.ts";

/** The milliseconds after which a run counts as hung. The runner itself ends a test file that hangs, much earlier. */
const _runLimit = 600_000;

/** What stands between the file and the name of a test. */
const _separator = ": ";

/** Has the renderer run the tests of all files, or of the one that is named. */
function RunTests(...file: readonly string[]): IFileFailures {
    const results = Path.join(mkdtempSync(Path.join(tmpdir(), "typescript-tests-")), "Results.json");
    execFileSync(process.execPath, ["TestRunner/RunTests.ts", results, ...file],
        { cwd: "PalworldRandomizer.DomRenderer", stdio: "inherit", timeout: _runLimit });
    return ReadFileResults(readFileSync(results, "utf8"), _separator);
}

/**
 * Runs the file of the test again, or the file that failed beside its tests, whose tests then all have to pass. The
 * file itself may not fail either.
 */
function RunAgain(name: string): string | null | undefined {
    const [file = ""] = name.split(_separator, 1);
    const { Tests: tests, Files: files } = RunTests(file);
    const own = name === file ? FailedTests(tests) : tests.get(name);
    return own === null ? files.get(file) : own;
}

const { Tests: _tests, Files: _files } = RunTests();
const _failedFiles: readonly (readonly [string, string | null])[] = [..._files]
    .filter(([, failure]) => failure !== null);
ReportLogic("TypeScript", RetryFailed(new Map([..._failedFiles, ..._tests]), RunAgain));