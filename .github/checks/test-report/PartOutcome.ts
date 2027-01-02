import type { ICheckResult } from "./ICheckResult.ts";
import type { IPartReport } from "./IPartReport.ts";
import { MostTries } from "./MostTries.ts";

/** Whether the last try of the check passed. */
function HasPassed(check: ICheckResult): boolean {
    return check.Tries.at(-1) === null;
}

/** The checks that passed only on a later try. */
function RetriedChecks(report: IPartReport): readonly ICheckResult[] {
    return report.Checks.filter(check => HasPassed(check) && check.Tries.length > 1);
}

/** The checks that did not pass, those without a try among them. */
function FailedChecks(report: IPartReport): readonly ICheckResult[] {
    return report.Checks.filter(check => !HasPassed(check));
}

/** The check as an entry of a Markdown list, with a block of code for each try that failed. */
function DescribeCheck(check: ICheckResult): string {
    const tries = check.Tries.map((failure, index) => {
        const text = failure ?? "Passed.";
        return `    Try ${String(index + 1)}:\n\n${text.replaceAll(/^/gm, "        ")}`;
    });
    return [`- ${check.Name}`, ...tries.length === 0 ? ["    Did not run."] : tries].join("\n\n");
}

/** The heading with the checks below it, or nothing without a check. */
function DescribeChecks(heading: string, checks: readonly ICheckResult[]): readonly string[] {
    return checks.length === 0 ? [] : [`#### ${heading}`, ...checks.map(DescribeCheck)];
}

/** The notes with a line for each, or nothing without one. */
function DescribeNotes(notes: readonly string[]): readonly string[] {
    return notes.length === 0 ? [] : ["#### Notes", notes.map(note => `- ${note.replaceAll(/\s+/g, " ")}`).join("\n")];
}

/** What the part did, in Markdown. Names each check that failed or needed a retry, with what each try showed. */
export function DescribePart(report: IPartReport): string {
    const failed = FailedChecks(report);
    const retried = RetriedChecks(report);
    const counts = [
        `Checks: ${String(report.Checks.length)}`,
        `failed: ${String(failed.length)}`,
        `passed only on a later try: ${String(retried.length)}`,
        `starts of a page or an app: ${String(report.Starts)} of at most ${String(report.StartLimit)}`,
        `repeated inputs to the system: ${String(report.RepeatedInputs)}`,
    ];
    return [
        `### ${report.Part}`,
        `${counts.join(", ")}.`,
        ...DescribeChecks("Failed", failed),
        ...DescribeChecks("Passed only on a later try", retried),
        ...DescribeNotes(report.Notes ?? []),
    ].join("\n\n");
}

/** Why the part has to fail its job, with one entry for each reason, or none when it passed. */
export function PartProblems(report: IPartReport): readonly string[] {
    const { Checks: checks, Starts: starts, StartLimit: limit } = report;
    const failed = FailedChecks(report).map(check => check.Name);
    const tooOften = checks.filter(check => check.Tries.length > MostTries).map(check => check.Name);
    const tooManyStarts = `The part started ${String(starts)} pages or apps, and its limit is ${String(limit)}. `
        + "Write the new test without a page, or put it into a check that has one.";
    return [
        ...checks.length === 0 ? ["No check ran."] : [],
        ...failed.length === 0 ? [] : [`These checks failed: ${failed.join("; ")}.`],
        ...tooOften.length === 0 ? []
            : [`These checks ran more than ${String(MostTries)} times: ${tooOften.join("; ")}.`],
        ...starts <= limit ? [] : [tooManyStarts],
    ];
}