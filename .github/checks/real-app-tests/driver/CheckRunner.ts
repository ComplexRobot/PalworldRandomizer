import { Within } from "../../host-questions/Within.ts";
import type { ICheckResult } from "../../test-report/ICheckResult.ts";
import type { CheckTry } from "./CheckTry.ts";
import { GetsInput } from "./GetsInput.ts";
import type { ICheck } from "./ICheck.ts";
import type { IMachine } from "./IMachine.ts";
import { InWords } from "./InWords.ts";
import type { IPartRunner } from "./IPartRunner.ts";
import type { LateFailures } from "./LateFailures.ts";
import { SharedApp } from "./SharedApp.ts";
import { Stage } from "./Stage.ts";
import { TriesOfChecks } from "./TriesOfChecks.ts";

/** The most milliseconds that a try of a check may take. */
const _checkLimit = 90_000;

/** How many checks without input run at once. */
const _togetherCount = 4;

/** Runs the checks on a machine. A check that failed runs again alone, from new starts of the app. */
export class CheckRunner implements IPartRunner<ICheck> {
    /** The machine. */
    private readonly _machine: IMachine;

    /** The folder with the made-up files of the game. */
    private readonly _madeUpFiles: string;

    /** Takes what fails after a check or beside it. */
    private readonly _late: LateFailures;

    /** The tries of each check so far. */
    private _tries = new TriesOfChecks<ICheck>([]);

    /** The number of starts of the app for the first tries. */
    private _startCount = 0;

    /** The check of each input that a check sent again, with the reason. */
    private readonly _repeatedInputs: string[] = [];

    /** Whether no other try starts. */
    private _isOver = false;

    /** Runs on the machine with the files in the folder. */
    public constructor(machine: IMachine, madeUpFiles: string, late: LateFailures) {
        this._machine = machine;
        this._madeUpFiles = madeUpFiles;
        this._late = late;
    }

    /** IPartRunner. A start in place of one that a failure spoiled counts too. */
    public get StartCount(): number {
        return this._startCount;
    }

    /** IPartRunner. */
    public get RepeatedInputs(): readonly string[] {
        return this._repeatedInputs;
    }

    /** IPartRunner. */
    public get Results(): readonly ICheckResult[] {
        return this._tries.Results;
    }

    /** IPartRunner. */
    public Stop(): void {
        this._isOver = true;
    }

    /** IPartRunner. */
    public async Run(checks: readonly ICheck[]): Promise<void> {
        const start = performance.now();
        this._tries = new TriesOfChecks(checks);
        const apart = checks.filter(check => check.Kind === "Apart");
        const withInput = checks.filter(GetsInput);

        if (this._machine.HidesApps) {
            await Promise.all([this.RunTogether(apart), this.RunInTurn(withInput)]);
        } else {
            await this.RunTogether(apart);
            await this.RunInTurn(withInput);
        }

        await this.RunTogether(checks.filter(check => check.Kind === "Alone"), 1);

        console.log(`The first tries took ${String(Math.round(performance.now() - start))} ms.`);

        for (let failed = this._tries.ToRepeat; failed !== undefined && !this._isOver; failed = this._tries.ToRepeat) {
            await this.RunAlone(failed);
        }

        await this._machine.StateSaver.Finish();
    }

    /** Runs the checks without input, as many at once as the count says. */
    private async RunTogether(checks: readonly ICheck[], count: number = _togetherCount): Promise<void> {
        const left = checks.values();
        await Promise.all(Array.from({ length: count }, async () => {
            for (const check of left) {
                if (this._isOver) {
                    return;
                }

                const stage = this.StageApart();
                await this.Try(check, stage);
                this._startCount += stage.StartCount;
            }
        }));
    }

    /** Runs the checks with input one after another. Those that only need a new page share an app. */
    private async RunInTurn(checks: readonly ICheck[]): Promise<void> {
        const shared = this.NewShared();

        for (const check of checks) {
            if (this._isOver) {
                break;
            }

            const stage = this.StageWithInput(shared);
            const attempt = await this.Try(check, stage, shared);
            this._startCount += stage.StartCount;

            if (attempt.Outcome !== null) {
                await this.StartAnew(attempt, shared);
            }
        }

        await shared.Close();
        this._startCount += shared.StartCount;
    }

    /**
     * Runs the check while no other one runs. An app that it shares then loads its page again, as for a next check,
     * because an error that comes each time only then has to show here too.
     */
    private async RunAlone(check: ICheck): Promise<void> {
        const shared = this.NewShared();
        const stage = GetsInput(check) ? this.StageWithInput(shared) : this.StageApart();
        const attempt = await this.Try(check, stage, shared);

        if (attempt.Outcome === null && shared.IsOpen) {
            // The page can open a new app, whose errors belong to this try too.
            await this._late.Follow(attempt, async () => {
                await shared.NewPage();
            }).catch((error: unknown) => {
                this._late.Add([attempt], `no new page after it: ${InWords(error)}`);
            });
        }

        await this.StartAnew(attempt, shared);
    }

    /** A stage for a check whose apps get no input. */
    private StageApart(): Stage {
        return new Stage(this._machine, this._madeUpFiles, true);
    }

    /** A stage for a check with input, with the app that it can share, or for that app itself. */
    private StageWithInput(shared: SharedApp | null = null): Stage {
        return new Stage(this._machine, this._madeUpFiles, false, shared);
    }

    /** An app for checks that share one. */
    private NewShared(): SharedApp {
        return new SharedApp(() => this.StageWithInput(), this._late);
    }

    /** Closes the app that the check shared and makes the screen as new. */
    private async StartAnew(attempt: CheckTry, shared: SharedApp): Promise<void> {
        try {
            await shared.Close();
            await this._machine.Renew();
        } catch (error: unknown) {
            this._late.Add([attempt], `no new screen after it: ${InWords(error)}`);
        }
    }

    /** Saves the state of the apps when the try failed, unless an earlier one did. */
    private async SaveFailed(attempt: CheckTry, stage: Stage, shared?: SharedApp): Promise<void> {
        if (attempt.Outcome !== null) {
            await stage.SaveState();
            await shared?.SaveState();
        }
    }

    /**
     * Runs the check once on the stage, ends its apps, and gives what became of it. What the apps did wrong without a
     * failure of the check makes a failed try too, after which the check runs again.
     */
    private async Try(check: ICheck, stage: Stage, shared?: SharedApp): Promise<CheckTry> {
        const attempt = this._tries.Begin(check);
        const start = performance.now();
        const failure = await Within("the whole check", this._late.Follow(attempt, () =>
            check.Run(stage)), _checkLimit).then(() => null, (error: unknown) => InWords(error));

        if (failure !== null) {
            const above = `${await shared?.WindowsAbove() ?? ""}${await stage.WindowsAbove()}`;
            const history = `${shared?.History ?? ""}${stage.History}`;
            const screen = this._machine.ScreenOutput;
            attempt.Fail([failure, "The windows above the app:", above, "The last states and inputs:", history,
                ...screen === "" ? [] : ["What the programs of the screen wrote:", screen]].join("\n"));
        }

        const time = Math.round(performance.now() - start);
        await this.SaveFailed(attempt, stage, shared);

        if (GetsInput(check)) {
            await this._machine.Rest().catch((error: unknown) => {
                this._late.Add([attempt], InWords(error));
            });
            await this.SaveFailed(attempt, stage, shared);
        }

        (await stage.Close(check.LoggedErrors)).forEach(problem => {
            this._late.Add([attempt], problem);
        });
        await shared?.TakeProblems(check.LoggedErrors);
        this._repeatedInputs.push(...stage.RepeatedInputs.map(reason =>
            `${check.Name}: sent an input again. ${reason}`));
        attempt.End();
        const outcome = attempt.Outcome;
        console.log(`${outcome === null ? "passed" : "FAILED"} in ${String(time)} ms: ${check.Name}`);

        if (outcome !== null) {
            console.log(outcome);
        }

        return attempt;
    }
}