import { appendFileSync } from "node:fs";
import type { IPartReport } from "./IPartReport.ts";
import { DescribePart, PartProblems } from "./PartOutcome.ts";

/** The variable with the path of the file whose text GitHub shows in the summary of the run. */
const _summaryVariable = "GITHUB_STEP_SUMMARY";

/** Writes the text into the log and the summary of the run. Throws an error where no job of GitHub Actions runs. */
export function AddToSummary(text: string, environment: Readonly<NodeJS.ProcessEnv> = process.env): void {
    const summary = environment[_summaryVariable];

    if (summary === undefined) {
        throw new Error(`${_summaryVariable} is not set. The tests run only in a job of GitHub Actions.`);
    }

    console.log(text);
    appendFileSync(summary, `${text}\n\n`, "utf8");
}

/**
 * Writes what the part did into the log and into the summary of the run. Throws an error, which fails the job when
 * nothing catches it, if a check failed or ran too often, if no check ran, or if the part started more pages or apps
 * than its limit. Throws one before it writes anything if the environment names no file for the summary, as outside a
 * job of GitHub Actions. Call it once, after the last try of the last check.
 */
export function ReportPart(report: IPartReport, environment: Readonly<NodeJS.ProcessEnv> = process.env): void {
    AddToSummary(DescribePart(report), environment);
    const problems = PartProblems(report);

    if (problems.length > 0) {
        throw new Error(`${report.Part}: ${problems.join(" ")}`);
    }
}