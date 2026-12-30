// Usage: node .github/checks/host-questions/RunQuestions.ts <desktop, chromium, firefox or webkit> <Python>
// Asks the real host and the made-up one the same questions, and fails for each different and each late answer. desktop
// needs the app of BuildAskingApp.ts, and on Linux a desktop session. A browser needs the published browser version and
// the browser of Playwright. A new start asks a question with a wrong answer again, as often as test-report permits.
// What goes wrong at the end of a start fails the part at once, also when the start only asked something again.
import type { ICheckResult } from "../test-report/ICheckResult.ts";
import { ReportPart } from "../test-report/ReportPart.ts";
import { BrowserDriver } from "./BrowserDriver.ts";
import { BrowserNames } from "./BrowserName.ts";
import { CompareAnswers } from "./CompareAnswers.ts";
import { CompareKinds } from "./CompareKinds.ts";
import { DesktopDriver } from "./DesktopDriver.ts";
import { ExpectedEntries } from "./ExpectedEntries.ts";
import type { HostReport } from "./HostReport.ts";
import type { IHostDriver } from "./IHostDriver.ts";
import { LogProblem } from "./LogProblem.ts";
import { QuestionFiles } from "./QuestionFiles.ts";
import { QuestionTries } from "./QuestionTries.ts";
import { type Situation, SituationsOn } from "./Situation.ts";

/** Asks the questions of one system and notes the tries of each. */
class QuestionRun {
    /** The questions with their tries, and the end of each start. */
    private readonly _checks: ICheckResult[] = [];

    /** The kinds of the answers of the real host. */
    private readonly _kinds = new Set<string>();

    /** Starts the app. */
    private readonly _driver: IHostDriver;

    /** Takes what starts the app. */
    public constructor(driver: IHostDriver) {
        this._driver = driver;
    }

    /** Asks in each situation, and compares the kinds of the answers with the list of the made-up host. */
    public async Run(): Promise<void> {
        const { System: system } = this._driver;
        const situations = SituationsOn(system);

        for (const situation of situations) {
            await this.AskIn(situation);
        }

        this._checks.push({ Name: "The list of the covered answers", Tries: [CompareKinds(system, this._kinds)] });
        ReportPart({
            Part: `Host questions on ${system}`, Starts: situations.length, StartLimit: SituationsOn(system).length,
            RepeatedInputs: 0, Checks: this._checks,
        });
    }

    /** Asks in the situation until each question has a right answer or no further try. */
    private async AskIn(situation: Situation): Promise<void> {
        const start = `${situation}: the start of the app with all answers`;
        const tries = new QuestionTries(start);

        for (let number = 1; tries.NeedsStart; number++) {
            const name = `${situation}, start ${String(number)}`;
            // Names the start in the log when an error that nothing handles ends this program.
            console.log(name);
            const { Report: report, Late: late, Entries: entries } = await this._driver.Ask(situation);
            const isWhole = typeof report !== "string";
            const log = LogProblem(ExpectedEntries(this._driver.System, situation), entries, isWhole);
            const problems = [...late, ...log === null ? [] : [log]];
            this._checks.push({
                Name: `${name}: the end of the app and its error log`,
                Tries: [problems.length === 0 ? null : problems.join("\n")],
            });
            tries.Note(isWhole ? this.ProblemsIn(report, situation, start) : new Map([[start, report]]));
        }

        this._checks.push(...tries.Checks);
    }

    /** What is wrong with each answer of one start, which itself counts as a question. */
    private ProblemsIn(report: HostReport, situation: Situation, start: string): ReadonlyMap<string, string | null> {
        report.Real.Kinds.forEach(kind => this._kinds.add(kind));
        const problems = [...CompareAnswers(report)].map(([name, problem]) =>
            [`${situation}: ${name}`, problem] as const);
        return new Map([[start, null], ...problems]);
    }
}

/** Starts the driver of the part and asks. */
async function RunQuestions(): Promise<void> {
    const [part, python] = process.argv.slice(2);
    const browser = BrowserNames.find(name => name === part);

    if (python === undefined || (browser === undefined && part !== "desktop")) {
        throw new Error("Usage: node RunQuestions.ts <desktop, chromium, firefox or webkit> <Python>");
    }

    const files = new QuestionFiles(python);
    const driver = browser === undefined ? new DesktopDriver(files) : await BrowserDriver.Start(browser, files);

    try {
        await new QuestionRun(driver).Run();
    } finally {
        await driver.End();
        files.Unlock();
    }
}

await RunQuestions();