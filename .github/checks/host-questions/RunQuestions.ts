// Usage: node .github/checks/host-questions/RunQuestions.ts <desktop, chromium, firefox or webkit> <Python>
// Asks the real host and the made-up one the same questions, and fails for each different and each late answer. desktop
// needs the app of BuildAskingApp.ts, and on Linux a desktop session. A browser needs the published browser version and
// the browser of Playwright. A test of the logic cannot show these faults, because it hands the code answers of the
// system, of the browser and of .NET that it made up itself, and only a real host shows whether they are true.
// A start with a wrong answer, an error that came late or an error of its driver is a failed try, and another start
// asks again, as often as test-report permits.
import { ErrorText } from "../../../PalworldRandomizer.DomRenderer/Renderer/ErrorText.ts";
import { IsDesktop, type MadeUpSystem } from "../made-up-host/MadeUpSystem.ts";
import type { ICheckResult } from "../test-report/ICheckResult.ts";
import { ReportPart } from "../test-report/ReportPart.ts";
import { BrowserDriver, BrowserSystem } from "./BrowserDriver.ts";
import { type BrowserName, BrowserNames } from "./BrowserName.ts";
import { ProblemOf } from "./CompareAnswers.ts";
import { CompareKinds } from "./CompareKinds.ts";
import { DesktopDriver } from "./DesktopDriver.ts";
import { DesktopSystem } from "./DesktopSystem.ts";
import { ExpectedEntries } from "./ExpectedEntries.ts";
import type { IHostDriver } from "./IHostDriver.ts";
import type { IStartOutcome } from "./IStartOutcome.ts";
import { LateErrors } from "./LateErrors.ts";
import { LogProblem } from "./LogProblem.ts";
import { QuestionFiles } from "./QuestionFiles.ts";
import { QuestionTries } from "./QuestionTries.ts";
import { type Situation, SituationsOn } from "./Situation.ts";

/** The most starts of the desktop app that the first tries may take. */
const _desktopStarts = 6;

/** The most visits of a browser that the first tries may take. The usual start takes two. */
const _browserStarts = 8;

/** Asks the questions of one system and notes the tries of each. */
class QuestionRun {
    /** Where the host runs. */
    private readonly _system: MadeUpSystem;

    /** The questions with their tries, and the end of each start. */
    private readonly _checks: ICheckResult[] = [];

    /** The kinds of the answers of the real host. */
    private readonly _kinds = new Set<string>();

    /** The errors of this program that nothing handles. */
    private readonly _late = new LateErrors();

    /** The number of the pages or apps that the first tries started. */
    private _starts = 0;

    /** Takes where the host runs. */
    public constructor(system: MadeUpSystem) {
        this._system = system;
    }

    /** Has the driver ask in each situation, ends it and reports. */
    public async Run(startDriver: () => Promise<IHostDriver>): Promise<void> {
        await this.Try("The preparation of the questions", async () => {
            const driver = await startDriver();
            await this.AskAll(driver);
            await this.Try("The end of the driver", () => {
                driver.End();
            });
        });
        ReportPart({
            Part: `Host questions on ${this._system}`, Starts: this._starts, RepeatedInputs: 0, Checks: this._checks,
            StartLimit: IsDesktop(this._system) ? _desktopStarts : _browserStarts,
        });
    }

    /** Does the work around the questions, and notes it as a failed check when it fails. */
    private async Try(name: string, work: () => Promise<void> | void): Promise<void> {
        const problems: string[] = [];

        try {
            await work();
        } catch (error: unknown) {
            problems.push(ErrorText(error));
        }

        problems.push(...await this._late.Take());

        if (problems.length > 0) {
            this._checks.push({ Name: name, Tries: [problems.join("\n")] });
        }
    }

    /**
     * Asks in each situation, and then compares the kinds of the answers with the list of the made-up host. A host that
     * leaves a question of a situation unanswered at each try gets no more situations, because each would take as long.
     */
    private async AskAll(driver: IHostDriver): Promise<void> {
        for (const situation of SituationsOn(this._system)) {
            if (!await this.AskIn(driver, situation)) {
                this._checks.push({
                    Name: `The situations after ${situation}`,
                    Tries: [`They were left out, because no start in ${situation} had all answers.`],
                });
                return;
            }
        }

        this._checks.push({
            Name: "The list of the covered answers", Tries: [CompareKinds(this._system, this._kinds)],
        });
    }

    /**
     * Asks in the situation until each question has a right answer or no further try. Gives whether the last start had
     * all answers, right or wrong.
     */
    private async AskIn(driver: IHostDriver, situation: Situation): Promise<boolean> {
        const start = `${situation}: the start of the app with all answers, its error log and its end`;
        const tries = new QuestionTries(start);
        let isWhole = false;

        for (let number = 1; tries.NeedsStart; number++) {
            const outcome = await this.Start(driver, situation);
            const problems = new Map([
                [start, this.StartProblem(situation, outcome)] as const,
                ...outcome.Pairs.map(pair => [`${situation}: ${pair.Real.Name}`, ProblemOf(pair)] as const),
            ]);
            tries.Note(problems);
            isWhole = outcome.Broken === null;
            this._starts += number === 1 ? outcome.Starts : 0;
            outcome.Kinds.forEach(kind => this._kinds.add(kind));
            console.log(`${situation}, start ${String(number)}: ${String(outcome.Pairs.length)} answers`);
            [...problems].filter(([, problem]) => problem !== null).forEach(([name, problem]) => {
                console.log(`Failed in this start: ${name}\n${String(problem)}`);
            });
        }

        this._checks.push(...tries.Checks);
        return isWhole;
    }

    /** Has the driver start the app. An error of the driver breaks the start off. */
    private async Start(driver: IHostDriver, situation: Situation): Promise<IStartOutcome> {
        const outcome = await driver.Ask(situation).catch((error: unknown): IStartOutcome => ({
            Pairs: [], Kinds: [], Broken: `The driver failed: ${ErrorText(error)}`, Late: [], Entries: [], Starts: 1,
        }));
        return { ...outcome, Late: [...outcome.Late, ...await this._late.Take()] };
    }

    /** What is wrong with the start beside the answers, or null. */
    private StartProblem(situation: Situation, outcome: IStartOutcome): string | null {
        const { Broken: broken, Late: late, Entries: entries } = outcome;
        const log = LogProblem(ExpectedEntries(this._system, situation), entries, broken === null);
        const problems = [broken, ...late, log].filter(problem => problem !== null);
        return problems.length === 0 ? null : problems.join("\n");
    }
}

/** Starts the driver with the files of the questions, which it needs until its end. */
async function StartDriver(browser: BrowserName | undefined, python: string): Promise<IHostDriver> {
    const files = new QuestionFiles(python);
    const driver = browser === undefined ? new DesktopDriver(files) : await BrowserDriver.Start(browser, files);
    return {
        Ask: situation => driver.Ask(situation),

        /** Ends the driver, and lets the system read the files again. */
        End() {
            files.Unlock();
            driver.End();
        },
    };
}

/** Asks on the system of the part. */
async function RunQuestions(): Promise<void> {
    const [part, python] = process.argv.slice(2);
    const browser = BrowserNames.find(name => name === part);

    if (python === undefined || (browser === undefined && part !== "desktop")) {
        throw new Error("Usage: node RunQuestions.ts <desktop, chromium, firefox or webkit> <Python>");
    }

    await new QuestionRun(browser === undefined ? DesktopSystem() : BrowserSystem(browser))
        .Run(() => StartDriver(browser, python));
}

try {
    await RunQuestions();
} catch (error: unknown) {
    console.error(ErrorText(error));
    process.exitCode = 1;
}

// Ends a browser that hung in a start before, which would keep this program from its end, once the output is written.
process.stdout.write("", () => {
    process.exit();
});