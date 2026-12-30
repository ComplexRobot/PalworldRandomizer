import type { ICheckResult } from "../../test-report/ICheckResult.ts";
import { MostTries } from "../../test-report/MostTries.ts";
import { CheckTry } from "./CheckTry.ts";
import type { ICheck } from "./ICheck.ts";
import type { IMachine } from "./IMachine.ts";
import { InWords } from "./InWords.ts";
import type { LateFailures } from "./LateFailures.ts";
import { SharedApp } from "./SharedApp.ts";
import { Stage } from "./Stage.ts";
import { Within } from "./Waits.ts";

/** The most milliseconds that a try of a check may take. */
const _checkLimit = 90_000;

/** How many checks without input run at once. */
const _togetherCount = 4;

/** Runs the checks on a machine. A check that failed runs again alone, from new starts of the app. */
export class CheckRunner {
    /** The machine. */
    private readonly _machine: IMachine;

    /** The folder with the made-up files of the game. */
    private readonly _madeUpFiles: string;

    /** Takes what fails after a check or beside it. */
    private readonly _late: LateFailures;

    /** The tries of each check so far. */
    private readonly _tries = new Map<ICheck, CheckTry[]>();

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

    /** How often the app started for the first tries. A start in place of one that a failure spoiled counts too. */
    public get StartCount(): number {
        return this._startCount;
    }

    /** The check of each input that a window drag or a dialog of the system lost and that went out again, and why. */
    public get RepeatedInputs(): readonly string[] {
        return this._repeatedInputs;
    }

    /** The tries of each check so far. */
    public get Results(): readonly ICheckResult[] {
        return [...this._tries].map(([check, tries]) =>
            ({ Name: check.Name, Tries: tries.map(attempt => attempt.Result) }));
    }

    /** Starts no other try from now on. */
    public Stop(): void {
        this._isOver = true;
    }

    /** Runs the checks until each one passed or has no try left. */
    public async Run(checks: readonly ICheck[]): Promise<void> {
        const start = performance.now();
        checks.forEach(check => this._tries.set(check, []));
        const apart = checks.filter(check => check.Kind === "Apart");
        const withInput = checks.filter(check => check.Kind !== "Apart");

        if (this._machine.HidesApps) {
            await Promise.all([this.RunTogether(apart), this.RunInTurn(withInput)]);
        } else {
            await this.RunTogether(apart);
            await this.RunInTurn(withInput);
        }

        console.log(`The first tries took ${String(Math.round(performance.now() - start))} ms.`);

        // A late failure can still spoil the try of a check that passed.
        for (let failed = this.CheckToRepeat; failed !== undefined; failed = this.CheckToRepeat) {
            await this.RunAlone(failed);
        }
    }

    /** The first check whose last try failed and which may run again, or undefined. */
    private get CheckToRepeat(): ICheck | undefined {
        if (this._isOver) {
            return undefined;
        }

        const [check] = [...this._tries].find(([, tries]) =>
            tries.length < MostTries && tries.at(-1)?.Outcome !== null) ?? [];
        return check;
    }

    /** Runs the checks without input, some at once. */
    private async RunTogether(checks: readonly ICheck[]): Promise<void> {
        const left = checks.values();
        await Promise.all(Array.from({ length: _togetherCount }, async () => {
            for (const check of left) {
                if (this._isOver) {
                    return;
                }

                const stage = new Stage(this._machine, this._madeUpFiles, true);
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

            const stage = new Stage(this._machine, this._madeUpFiles, false, shared);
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
        const stage = check.Kind === "Apart" ? new Stage(this._machine, this._madeUpFiles, true)
            : new Stage(this._machine, this._madeUpFiles, false, shared);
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

    /** An app for checks that share one. */
    private NewShared(): SharedApp {
        return new SharedApp(() => new Stage(this._machine, this._madeUpFiles, false), this._late);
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

    /**
     * Runs the check once on the stage, ends its apps, and gives what became of it. What the apps did wrong without a
     * failure of the check makes a failed try too, after which the check runs again.
     */
    private async Try(check: ICheck, stage: Stage, shared?: SharedApp): Promise<CheckTry> {
        const attempt = new CheckTry(check.Name);
        this._tries.get(check)?.push(attempt);
        const start = performance.now();
        const failure = await Within(_checkLimit, "the whole check", this._late.Follow(attempt, () =>
            check.Run(stage))).then(() => null, (error: unknown) => InWords(error));

        if (failure !== null) {
            const above = `${await shared?.WindowsAbove() ?? ""}${await stage.WindowsAbove()}`;
            const history = `${shared?.History ?? ""}${stage.History}`;
            attempt.Fail(`${failure}\nThe windows above the app:\n${above}\nThe last states and inputs:\n${history}`);
        }

        const time = Math.round(performance.now() - start);

        if (check.Kind !== "Apart") {
            await this._machine.Rest().catch((error: unknown) => {
                this._late.Add([attempt], InWords(error));
            });
        }

        (await stage.Close(check.LoggedErrors)).forEach(problem => {
            this._late.Add([attempt], problem);
        });
        shared?.TakeProblems(check.LoggedErrors);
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