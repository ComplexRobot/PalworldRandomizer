import type { ICheckResult } from "../../test-report/ICheckResult.ts";
import { InWords } from "../driver/InWords.ts";
import type { LateFailures } from "../driver/LateFailures.ts";
import { TriesOfChecks } from "../driver/TriesOfChecks.ts";
import { Within } from "../driver/Waits.ts";
import type { ISafariCheck } from "./ISafariCheck.ts";
import type { SafariMachine } from "./SafariMachine.ts";
import { SafariStage } from "./SafariStage.ts";

/**
 * The most milliseconds that a try of a check may take. Two checks that stand still at each try then end within the
 * limit of the step, and the report names them.
 */
const _checkLimit = 60_000;

/** The start of Safari, which every other check needs. Each first try and each try after a failure opens Safari. */
const _start: ISafariCheck = {
    Name: "Safari opens and shows a page",

    /** Has nothing left to do. */
    Run() {
        return Promise.resolve();
    },
};

/** Runs the checks in Safari one after another. A check that failed runs again in a new Safari. */
export class SafariRunner {
    /** The Mac with Safari. */
    private readonly _machine: SafariMachine;

    /** The folder with the made-up files of the game. */
    private readonly _madeUpFiles: string;

    /** Takes what fails after a check or beside it. */
    private readonly _late: LateFailures;

    /** Whether the next try has to open Safari. */
    private _mustOpen = true;

    /** How often the first tries loaded the app. */
    private _loadCount = 0;

    /** How often the checks sent input again that a dialog lost. */
    private _repeatedInputs = 0;

    /** Runs on the machine with the files in the folder. */
    public constructor(machine: SafariMachine, madeUpFiles: string, late: LateFailures) {
        this._machine = machine;
        this._madeUpFiles = madeUpFiles;
        this._late = late;
    }

    /** How often the first tries loaded the app. */
    public get LoadCount(): number {
        return this._loadCount;
    }

    /** How often the checks sent input again that a dialog lost. */
    public get RepeatedInputs(): number {
        return this._repeatedInputs;
    }

    /** Runs the checks, and gives the tries of each. Without Safari, none of them gets a try. */
    public async Run(checks: readonly ISafariCheck[]): Promise<readonly ICheckResult[]> {
        if (checks.length === 0) {
            return [];
        }

        const start = performance.now();
        const starts = await this.RunAll([_start]);
        const hasSafari = starts.every(({ Tries: tries }) => tries.at(-1) === null);
        const results = hasSafari ? await this.RunAll(checks) : checks.map(({ Name: name }) =>
            ({ Name: name, Tries: [] }));
        console.log(`The checks and the start of Safari took ${String(Math.round(performance.now() - start))} ms.`);
        return [...starts, ...results];
    }

    /** Runs each of the checks, and then again those that failed. */
    private async RunAll(checks: readonly ISafariCheck[]): Promise<readonly ICheckResult[]> {
        const tries = new TriesOfChecks(checks);

        for (const check of checks) {
            this._loadCount += await this.Try(check, tries);
        }

        for (let failed = tries.ToRepeat; failed !== undefined; failed = tries.ToRepeat) {
            await this.Try(failed, tries);
        }

        return tries.Results;
    }

    /** Runs the check once, and gives how often it loaded the app. */
    private async Try(check: ISafariCheck, tries: TriesOfChecks<ISafariCheck>): Promise<number> {
        const attempt = tries.Begin(check);
        const start = performance.now();
        const { Link: link } = this._machine;
        const faultCount = link.Faults.length;
        const stage = new SafariStage(this._machine, this._madeUpFiles, check.LoggedErrors);
        const failure = await Within(_checkLimit, "the whole check", this._late.Follow(attempt, async () => {
            if (this._mustOpen) {
                await this._machine.Renew();
            }

            await check.Run(stage);
            await stage.Leave();
        })).then(() => null, (error: unknown) => InWords(error));

        if (failure !== null) {
            attempt.Fail(`${failure}\nThe last inputs and dialogs:\n${this._machine.History}`);
        }

        link.Faults.slice(faultCount).forEach(fault => {
            attempt.Fail(`The page told an error: ${fault}`);
        });
        stage.Close();
        this._mustOpen = attempt.Outcome !== null;
        this._repeatedInputs += stage.RepeatedInputs;
        const time = String(Math.round(performance.now() - start));
        console.log(`${attempt.Outcome === null ? "passed" : "FAILED"} in ${time} ms: ${check.Name}`);

        if (attempt.Outcome !== null) {
            console.log(attempt.Outcome);
        }

        return stage.LoadCount;
    }
}