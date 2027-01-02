import { Within } from "../../host-questions/Within.ts";
import type { ICheckResult } from "../../test-report/ICheckResult.ts";
import { InWords } from "../driver/InWords.ts";
import type { IPartRunner } from "../driver/IPartRunner.ts";
import type { LateFailures } from "../driver/LateFailures.ts";
import { TriesOfChecks } from "../driver/TriesOfChecks.ts";
import type { ISafariCheck } from "./ISafariCheck.ts";
import type { SafariMachine } from "./SafariMachine.ts";
import { SafariStage } from "./SafariStage.ts";
import { SaveFailedPage, SaveLimit } from "./SaveFailedPage.ts";

/**
 * The most milliseconds that a try of a check may take, together with what a failed one saves, and without that. All
 * tries of a check that stands still at each one then end before the deadline of the report.
 */
const _tryLimit = 60_000;
const _checkLimit = _tryLimit - SaveLimit;

/** The start of Safari, which every other check needs. Each of its tries and each try after a failure opens Safari. */
const _start: ISafariCheck = {
    Name: "Safari opens and shows a page",

    /** Has nothing left to do. */
    Run() {
        return Promise.resolve();
    },
};

/** Runs the checks in Safari one after another. A check that failed runs again in a new Safari. */
export class SafariRunner implements IPartRunner<ISafariCheck> {
    /** The Mac with Safari. */
    private readonly _machine: SafariMachine;

    /** The folder with the made-up files of the game. */
    private readonly _madeUpFiles: string;

    /** Takes what fails after a check or beside it. */
    private readonly _late: LateFailures;

    /** Whether the last try failed, after which the next one opens Safari again. */
    private _hasFailed = false;

    /** The tries of the start of Safari. */
    private readonly _starts = new TriesOfChecks([_start]);

    /** The tries of each check so far. */
    private _tries = new TriesOfChecks<ISafariCheck>([]);

    /** How often the first tries loaded the app. */
    private _loadCount = 0;

    /** How many tries failed. */
    private _failureCount = 0;

    /** The check of each input that a check sent again, with the reason. */
    private readonly _repeatedInputs: string[] = [];

    /** Whether no other try starts. */
    private _isOver = false;

    /** Runs on the machine with the files in the folder. */
    public constructor(machine: SafariMachine, madeUpFiles: string, late: LateFailures) {
        this._machine = machine;
        this._madeUpFiles = madeUpFiles;
        this._late = late;
    }

    /** IPartRunner. */
    public get Results(): readonly ICheckResult[] {
        return [...this._starts.Results, ...this._tries.Results];
    }

    /** IPartRunner. */
    public get StartCount(): number {
        return this._loadCount;
    }

    /** IPartRunner. */
    public get RepeatedInputs(): readonly string[] {
        return this._repeatedInputs;
    }

    /** IPartRunner. Without Safari, none of the checks gets a try. */
    public async Run(checks: readonly ISafariCheck[]): Promise<void> {
        const start = performance.now();
        this._tries = new TriesOfChecks(checks);

        if (checks.length > 0) {
            await this.RunAll([_start], this._starts);
        }

        if (this._starts.Results.every(({ Tries: tries }) => tries.at(-1) === null)) {
            await this.RunAll(checks, this._tries);
            // An error of the start that came only during the checks can come again, so a check runs in the same try.
            await this.RunAll([], this._starts, checks[0]);
        }

        console.log(`The checks and the start of Safari took ${String(Math.round(performance.now() - start))} ms.`);
    }

    /** IPartRunner. */
    public Stop(): void {
        this._isOver = true;
    }

    /** Runs each of the checks, and then again those that failed, with the steps of the other check if given. */
    private async RunAll(checks: readonly ISafariCheck[], tries: TriesOfChecks<ISafariCheck>,
        other?: ISafariCheck): Promise<void> {
        for (const check of checks) {
            if (this._isOver) {
                return;
            }

            this._loadCount += await this.Try(check, tries);
        }

        for (let failed = tries.ToRepeat; failed !== undefined && !this._isOver; failed = tries.ToRepeat) {
            await this.Try(failed, tries, other);
        }
    }

    /** Runs the check once, by the steps of the other one if given, and gives how often it loaded the app. */
    private async Try(check: ISafariCheck, tries: TriesOfChecks<ISafariCheck>, other = check): Promise<number> {
        const attempt = tries.Begin(check);
        const start = performance.now();
        const { Link: link } = this._machine;
        const faultCount = link.Faults.length;
        const stage = new SafariStage(this._machine, this._madeUpFiles, other.LoggedErrors);
        const failure = await Within("the whole check", this._late.Follow(attempt, async () => {
            if (this._hasFailed || check === _start) {
                await this._machine.Renew();
            }

            await other.Run(stage);
            await stage.Leave();
        }), _checkLimit).then(() => null, (error: unknown) => InWords(error));

        if (failure !== null) {
            attempt.Fail(`${failure}\nThe last inputs and dialogs:\n${this._machine.History}`);
        }

        link.Faults.slice(faultCount).forEach(fault => {
            attempt.Fail(`The page told an error: ${fault}`);
        });

        if (attempt.Outcome !== null) {
            await SaveFailedPage(stage, `Failure-${String(++this._failureCount)}`);
        }

        stage.Close();
        this._hasFailed = attempt.Outcome !== null;
        this._repeatedInputs.push(...stage.RepeatedInputs.map(reason =>
            `${check.Name}: sent an input again. ${reason}`));
        attempt.End();
        const time = String(Math.round(performance.now() - start));
        console.log(`${attempt.Outcome === null ? "passed" : "FAILED"} in ${time} ms: ${check.Name}`);

        if (attempt.Outcome !== null) {
            console.log(attempt.Outcome);
        }

        return stage.LoadCount;
    }
}