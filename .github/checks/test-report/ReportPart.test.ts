import Assert from "node:assert/strict";
import { mkdtempSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import Path from "node:path";
import { mock, test } from "node:test";
import type { IPartReport } from "./IPartReport.ts";
import { ReportPart } from "./ReportPart.ts";

/** A part with one check that passed at once and as many starts as it may have. */
const _passed: IPartReport = {
    Part: "Interface in Firefox",
    Checks: [{ Name: "A tab closes", Tries: [null] }],
    Starts: 1,
    StartLimit: 1,
    RepeatedInputs: 0,
};

/**
 * Reports the part, and gives the text in the summary with the message of the error, or null when none was thrown.
 * Keeps the output from the log, in which GitHub would take the errors of the made-up checks for real ones.
 */
function Reported(report: IPartReport): readonly [string, string | null] {
    const folder = mkdtempSync(Path.join(tmpdir(), "test-report-"));
    const summary = Path.join(folder, "Summary.md");
    const log = mock.method(console, "log", () => undefined);

    try {
        ReportPart(report, { GITHUB_STEP_SUMMARY: summary });
        return [readFileSync(summary, "utf8"), null];
    } catch (error) {
        Assert.ok(error instanceof Error);
        return [readFileSync(summary, "utf8"), error.message];
    } finally {
        log.mock.restore();
        rmSync(folder, { recursive: true });
    }
}

await test("a part whose checks passed at once passes, and the summary has its counts", () => {
    Assert.deepEqual(Reported(_passed), ["### Interface in Firefox\n\nChecks: 1, failed: 0, passed only on a later "
        + "try: 0, starts of a page or an app: 1 of at most 1, repeated inputs to the system: 0.\n\n", null]);
});

await test("a check that passed on a later try passes, and the summary names it with each failure", () => {
    const [summary, error] = Reported({
        ..._passed, Checks: [..._passed.Checks, { Name: "A tab opens", Tries: ["click New tab\nshown: 1 tab", null] }],
    });
    Assert.equal(error, null);
    Assert.match(summary, /Checks: 2, failed: 0, passed only on a later try: 1,/);
    Assert.ok(summary.endsWith("#### Passed only on a later try\n\n- A tab opens\n\n    Try 1:\n\n"
        + "        click New tab\n        shown: 1 tab\n\n    Try 2:\n\n        Passed.\n\n"));
    Assert.doesNotMatch(summary, /A tab closes/);
});

await test("a part with a note passes, and the summary has a line for the note", () => {
    const [summary, error] = Reported({ ..._passed, Notes: ["A tab closes: sent an input again\nafter 10 ms"] });
    Assert.equal(error, null);
    Assert.ok(summary.endsWith("#### Notes\n\n- A tab closes: sent an input again after 10 ms\n\n"));
});

await test("a check that failed on each try fails the part, and the summary names it", () => {
    const [summary, error] = Reported({
        ..._passed, Checks: [{ Name: "A tab opens", Tries: ["one", "two", "three"] }],
    });
    Assert.equal(error, "Interface in Firefox: These checks failed: A tab opens.");
    Assert.match(summary, /#### Failed\n\n- A tab opens\n\n {4}Try 1:\n\n {8}one\n\n {4}Try 2:/);
});

await test("a check without a try fails the part", () => {
    const [summary, error] = Reported({ ..._passed, Checks: [..._passed.Checks, { Name: "A tab opens", Tries: [] }] });
    Assert.equal(error, "Interface in Firefox: These checks failed: A tab opens.");
    Assert.match(summary, /- A tab opens\n\n {4}Did not run\./);
});

await test("a check that ran a fourth time fails the part", () => {
    const [, error] = Reported({ ..._passed, Checks: [{ Name: "A tab opens", Tries: ["one", "two", "three", null] }] });
    Assert.equal(error, "Interface in Firefox: These checks ran more than 3 times: A tab opens.");
});

await test("a part without a check fails", () => {
    const [, error] = Reported({ ..._passed, Checks: [] });
    Assert.equal(error, "Interface in Firefox: No check ran.");
});

await test("one start more than the limit fails the part", () => {
    const [, error] = Reported({ ..._passed, Starts: 2 });
    Assert.match(error ?? "", /^Interface in Firefox: The part started 2 pages or apps, and its limit is 1\. /);
});

await test("a report outside a job of GitHub Actions fails", () => {
    Assert.throws(() => {
        ReportPart(_passed, {});
    }, /GITHUB_STEP_SUMMARY is not set/);
});