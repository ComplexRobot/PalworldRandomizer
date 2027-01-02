// Usage: node .github/checks/logic-tests/CSharpTests.ts, after csharp_tests_build.sh. Runs the C# tests that it built,
// and fails when one does not pass.
import { spawnSync, type SpawnSyncReturns } from "node:child_process";
import { existsSync, mkdtempSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import Path from "node:path";
import { FailedTests } from "./FailedTests.ts";
import type { ICSharpRun } from "./ICSharpRun.ts";
import { MethodOf, ReadCSharpResults } from "./ReadCSharpResults.ts";
import { ReportLogic } from "./ReportLogic.ts";
import { RetryFailed } from "./RetryFailed.ts";

/** The tests with everything that they use. */
const _tests = ".build/csharp-tests/CSharpTests.dll";

/** The most tests without a result that a failure names. */
const _mostNamed = 20;

/** The name of the check that all tests run to their end. */
const _wholeRun = "All C# tests run to their end";

/** The milliseconds after which a run of the tests ends itself. */
const _sessionLimit = 60_000;

/** The milliseconds after which a call of dotnet test counts as hung. */
const _callLimit = 2 * _sessionLimit;

/** The exit code of dotnet test when a test failed. */
const _failed = 1;

/** The settings of a run. It fails without a test. */
const _settings: readonly string[] =
    ["RunConfiguration.TreatNoTestsAsError=true", `RunConfiguration.TestSessionTimeout=${String(_sessionLimit)}`];

/** The setting by which .NET measures its code to compile it better, which costs these tests more than it saves. */
const _measuring = "DOTNET_TieredPGO";

/** Runs dotnet test on the tests with the options, and returns its exit code and its output. */
function RunDotNet(...options: readonly string[]): SpawnSyncReturns<string> {
    return spawnSync("dotnet", ["test", _tests, ...options], {
        encoding: "utf8", env: { ...process.env, [_measuring]: "0" }, maxBuffer: Infinity,
        stdio: ["ignore", "pipe", "inherit"], timeout: _callLimit,
    });
}

/**
 * The names, without their classes, of the first tests that have no result in the run, a line for each. After a run
 * that hung, the one that hangs can be among them.
 */
function ListOpen({ Failures: failures }: ICSharpRun): string {
    const ended = new Set([...failures.keys()].map(name => name.split(".").at(-1)));
    const names = RunDotNet("--list-tests").stdout.split("\n").filter(line => line.startsWith("    "))
        .map(line => MethodOf(line.trim()));
    return [...new Set(names)].filter(name => !ended.has(name)).slice(0, _mostNamed).join("\n");
}

/** Runs all tests, or those that the choice names. A run whose exit code does not fit its results was aborted. */
function RunTests(...choice: readonly string[]): ICSharpRun {
    const file = Path.join(mkdtempSync(Path.join(tmpdir(), "csharp-tests-")), "Results.trx");
    const { status, stdout } = RunDotNet("--logger", `trx;LogFileName=${file}`, "--", ..._settings,
        ...choice);
    const run = existsSync(file) ? ReadCSharpResults(readFileSync(file, "utf8"))
        : { Failures: new Map<string, null>(), Abort: "It left no results." };
    const expected = FailedTests(run.Failures) === null ? 0 : _failed;
    const isTold = status === expected || run.Abort !== "";
    return isTold ? run : { ...run, Abort: `It ended with ${String(status)}.\n${stdout}` };
}

/** Why the run did not come to its end, or null when it did. */
function AbortOf(run: ICSharpRun): string | null {
    return run.Abort === "" ? null : `${run.Abort}\nThe tests without a result:\n${ListOpen(run)}`;
}

/** Runs the test alone, or all tests again after a run that was aborted. Those then all have to pass. */
function RunAgain(name: string): string | null | undefined {
    if (name === _wholeRun) {
        const run = RunTests();
        return AbortOf(run) ?? FailedTests(run.Failures);
    }

    const place = name.lastIndexOf(".");
    const { Failures: failures, Abort: abort } = RunTests(
        `NUnit.Where=class == '${name.slice(0, place)}' and method == '${name.slice(place + 1)}'`);
    return abort === "" ? failures.get(name) : abort;
}

const _run = RunTests();
ReportLogic("C#", RetryFailed(new Map([[_wholeRun, AbortOf(_run)], ..._run.Failures]), RunAgain));