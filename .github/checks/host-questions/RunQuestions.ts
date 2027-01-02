// Usage: node .github/checks/host-questions/RunQuestions.ts <desktop, chromium, firefox or webkit> <Python>
// Asks the real host and the made-up one the same questions, and fails for each different and each late answer. desktop
// needs the app of BuildAskingApp.ts, and on Linux a desktop session. A browser needs the published browser version and
// the browser of Playwright. A test of the logic cannot show these faults, because it hands the code answers of the
// system, of the browser and of .NET that it made up itself, and only a real host shows whether they are true.
// A start with a wrong answer, an error that came late or an error of its driver is a failed try, and another start
// asks again, as often as test-report permits. The preparation and the end of the driver have as many tries.
import { ErrorText } from "../../../PalworldRandomizer.DomRenderer/Renderer/ErrorText.ts";
import { IsDesktop, type MadeUpSystem } from "../made-up-host/MadeUpSystem.ts";
import type { ICheckResult } from "../test-report/ICheckResult.ts";
import { MostTries } from "../test-report/MostTries.ts";
import { ReportPart } from "../test-report/ReportPart.ts";
import { AppData } from "./AppData.ts";
import { BrowserDriver, BrowserSystem } from "./BrowserDriver.ts";
import { type BrowserName, BrowserNames } from "./BrowserName.ts";
import { ProblemOf } from "./CompareAnswers.ts";
import { UnaskedProblem, UnlistedProblem } from "./CompareKinds.ts";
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

/**
 * The milliseconds after the start of this program from which the app does not start any more. The step ends without a
 * report after ten minutes for the desktop app, by system_checks.py, and after 15 for a browser, by tests.yml. The last
 * start can take two of them when it hangs.
 */
const _lastStart = 420_000;

/** Whether the app may still start. */
function HasTime(): boolean {
    return performance.now() < _lastStart;
}

/** Asks the questions of one system and notes the tries of each. */
class QuestionRun {
    /** Where the host runs. */
    private readonly _system: MadeUpSystem;

    /** The questions with their tries, and the end of each start. */
    private readonly _checks: ICheckResult[] = [];

    /** The kinds of the answers of the real host in the last start of each situation. */
    private readonly _kinds = new Map<Situation, readonly string[]>();

    /** The errors of this program that nothing handles. */
    private readonly _late = new LateErrors();

    /** What starts the app, or null before the preparation and after the end. */
    private _driver: IHostDriver | null = null;

    /** The number of the pages or apps that the first tries started. */
    private _starts = 0;

    /** Takes where the host runs. */
    public constructor(system: MadeUpSystem) {
        this._system = system;
    }

    /** Has the driver ask in each situation, ends it and reports. */
    public async Run(startDriver: () => Promise<IHostDriver>): Promise<void> {
        const isReady = await this.Try("The preparation of the questions", async () => {
            this.EndDriver();
            this._driver = await startDriver();
        });

        if (isReady && this._driver !== null) {
            await this.AskAll(this._driver);
        }

        await this.Try("The end of the driver", () => {
            this.EndDriver();
        });
        ReportPart({
            Part: `Host questions on ${this._system}`, Starts: this._starts, RepeatedInputs: 0, Checks: this._checks,
            StartLimit: IsDesktop(this._system) ? _desktopStarts : _browserStarts,
        });
    }

    /** Ends the driver, if one runs. */
    private EndDriver(): void {
        this._driver?.End();
        this._driver = null;
    }

    /**
     * Does the work around the questions, again after a failure and as often as test-report permits. Gives whether the
     * last try passed, and notes the tries when one failed. The work has to begin with a clean state.
     */
    private async Try(name: string, work: () => Promise<void> | void): Promise<boolean> {
        const tries: (string | null)[] = [];

        while (tries.length < MostTries && tries.at(-1) !== null) {
            const problem = await this.ProblemWith(work);
            tries.push(problem);

            if (problem !== null) {
                console.log(`Failed in try ${String(tries.length)}: ${name}\n${problem}`);
            }
        }

        if (tries.some(problem => problem !== null)) {
            this._checks.push({ Name: name, Tries: tries });
        }

        return tries.at(-1) === null;
    }

    /** What is wrong with the work or came late in it, or null. */
    private async ProblemWith(work: () => Promise<void> | void): Promise<string | null> {
        const problems: string[] = [];

        try {
            await work();
        } catch (error: unknown) {
            problems.push(ErrorText(error));
        }

        problems.push(...await this._late.Take());
        return problems.length === 0 ? null : problems.join("\n");
    }

    /**
     * Asks in each situation, and then looks for kinds of answers in the list of the made-up host that no question
     * brought about. Asks in no further situation after one whose last start broke off, because each could take as
     * long, and in none once the time is over.
     */
    private async AskAll(driver: IHostDriver): Promise<void> {
        for (const situation of SituationsOn(this._system)) {
            if (!HasTime()) {
                this._checks.push({
                    Name: `The situations from ${situation} on`,
                    Tries: [`They were left out, because the part ran longer than ${String(_lastStart)} ms.`],
                });
                return;
            }

            if (!await this.AskIn(driver, situation)) {
                this._checks.push({
                    Name: `The situations after ${situation}`,
                    Tries: [`They were left out, because the last start in ${situation} broke off.`],
                });
                return;
            }
        }

        this._checks.push({
            Name: "The list of the covered answers",
            Tries: [UnaskedProblem(this._system, [...this._kinds.values()].flat())],
        });
    }

    /**
     * Asks in the situation until each question has a right answer or no further try, or until the time is over. Gives
     * whether the last start got to its end, with right answers or wrong ones.
     */
    private async AskIn(driver: IHostDriver, situation: Situation): Promise<boolean> {
        const start = `${situation}: the start of the app up to its last question, its error log and its end`;
        const tries = new QuestionTries(start);
        let isWhole = false;
        let number = 0;

        do {
            number++;
            const outcome = await this.Start(driver, situation);
            const problems = new Map([
                [start, this.StartProblem(situation, outcome)] as const,
                ...outcome.Pairs.map(pair => [`${situation}: ${pair.Real.Name}`, ProblemOf(pair)] as const),
            ]);
            tries.Note(problems);
            isWhole = outcome.Broken === null;
            this._starts += number === 1 ? outcome.Starts : 0;
            this._kinds.set(situation, outcome.Kinds);
            console.log(`${situation}, start ${String(number)}: ${String(outcome.Pairs.length)} answers`);
            [...problems].filter(([, problem]) => problem !== null).forEach(([name, problem]) => {
                console.log(`Failed in this start: ${name}\n${String(problem)}`);
            });
        } while (tries.NeedsStart && HasTime());

        if (tries.NeedsStart) {
            console.log(`${situation} gets no further start, because the time of the part is over.`);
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

    /** What is wrong with the start beside the answers, such as a kind of answer that the list lacks, or null. */
    private StartProblem(situation: Situation, outcome: IStartOutcome): string | null {
        const { Broken: broken, Late: late, Entries: entries } = outcome;
        const log = LogProblem(ExpectedEntries(this._system, situation), entries, broken === null);
        const unlisted = UnlistedProblem(this._system, outcome.Kinds);
        const problems = [broken, ...late, log, unlisted].filter(problem => problem !== null);
        return problems.length === 0 ? null : problems.join("\n");
    }
}

/** Starts the driver of the browser, or that of the desktop app without one. */
async function NewDriver(browser: BrowserName | undefined, files: QuestionFiles): Promise<IHostDriver> {
    return browser === undefined ? new DesktopDriver(files, new AppData())
        : await BrowserDriver.Start(browser, files);
}

/**
 * Lets the system read the files again after the error that kept the driver from its start, because no end of a driver
 * does it then. Throws that error, together with the one that the files meet, if any.
 */
function UnlockAfter(error: unknown, files: QuestionFiles): never {
    try {
        files.Unlock();
    } catch (refusal: unknown) {
        throw new Error(`${ErrorText(error)}\nThe locked file stays locked: ${ErrorText(refusal)}`, { cause: error });
    }

    throw error;
}

/** Starts the driver with the files of the questions, which it needs until its end. */
async function StartDriver(browser: BrowserName | undefined, python: string): Promise<IHostDriver> {
    const files = new QuestionFiles(python);
    const driver = await NewDriver(browser, files).catch((error: unknown) => UnlockAfter(error, files));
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