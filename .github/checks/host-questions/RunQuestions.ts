// Usage: node .github/checks/host-questions/RunQuestions.ts <desktop, chromium, firefox or webkit> <Python>
// Asks the real host and the made-up one the same questions, and fails for each different and each late answer. desktop
// needs the app of BuildAskingApp.ts, and on Linux a desktop session. A browser needs the published browser version and
// the browser of Playwright. A question with a wrong answer is asked again in a new start, up to two times.
import { MostTries } from "../test-report/MostTries.ts";
import { ReportPart } from "../test-report/ReportPart.ts";
import { BrowserDriver } from "./BrowserDriver.ts";
import { BrowserNames } from "./BrowserName.ts";
import { CompareAnswers } from "./CompareAnswers.ts";
import { CompareKinds } from "./CompareKinds.ts";
import { DesktopDriver } from "./DesktopDriver.ts";
import type { IHostDriver } from "./IHostDriver.ts";
import { QuestionFiles } from "./QuestionFiles.ts";
import { type Situation, SituationsOn } from "./Situation.ts";

/** Asks the questions of one system and notes the tries of each. */
class QuestionRun {
    /** The tries of each question by its name with the situation. */
    private readonly _tries = new Map<string, (string | null)[]>();

    /** The kinds of the answers of the real host. */
    private readonly _kinds = new Set<string>();

    /** Starts the app. */
    private readonly _driver: IHostDriver;

    /** The number of the starts for the first tries. */
    private _starts = 0;

    /** Takes what starts the app. */
    public constructor(driver: IHostDriver) {
        this._driver = driver;
    }

    /** Asks in each situation, and compares the kinds of the answers with the list of the made-up host. */
    public async Run(): Promise<void> {
        const situations = SituationsOn(this._driver.System);

        for (const situation of situations) {
            this._starts++;
            await this.AskIn(situation);
        }

        this._tries.set("The list of the covered answers", [CompareKinds(this._driver.System, this._kinds)]);
        const part = `Host questions on ${this._driver.System}`;
        ReportPart({
            Part: part, Starts: this._starts, StartLimit: situations.length, RepeatedInputs: 0,
            Checks: [...this._tries].map(([name, tries]) => ({ Name: name, Tries: tries })),
        });
    }

    /** Asks in the situation until each question has a right answer or MostTries wrong ones. */
    private async AskIn(situation: Situation): Promise<void> {
        const start = `${situation}: the start of the app with all answers`;
        let open = await this.Try(situation, start, null);

        for (let tries = 1; tries < MostTries && open.size > 0; tries++) {
            open = await this.Try(situation, start, open);
        }
    }

    /** Asks once and notes the answers to the open questions, or to all for null. Gives the names that stay open. */
    private async Try(situation: Situation, start: string,
        open: ReadonlySet<string> | null): Promise<ReadonlySet<string>> {
        const answers = await this.AnswersIn(situation, start);
        const wrong = new Set<string>();
        answers.forEach((problem, name) => {
            if (open === null || open.has(name) || open.has(start)) {
                this._tries.set(name, [...this._tries.get(name) ?? [], problem]);
            }

            if (problem !== null && (open === null || open.has(name) || open.has(start))) {
                wrong.add(name);
            }
        });
        return wrong;
    }

    /** What is wrong with each answer of one start, which itself counts as a question. */
    private async AnswersIn(situation: Situation, start: string): Promise<ReadonlyMap<string, string | null>> {
        try {
            const report = await this._driver.Ask(situation);
            report.Real.Kinds.forEach(kind => this._kinds.add(kind));
            const problems = [...CompareAnswers(report)].map(([name, problem]) =>
                [`${situation}: ${name}`, problem] as const);
            return new Map([[start, null], ...problems]);
        } catch (error: unknown) {
            return new Map([[start, error instanceof Error ? error.stack ?? error.message : String(error)]]);
        }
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