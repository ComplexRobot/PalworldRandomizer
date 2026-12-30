import type { ICheckResult } from "../../test-report/ICheckResult.ts";
import { MostTries } from "../../test-report/MostTries.ts";
import type { ICheck } from "./ICheck.ts";
import type { IMachine } from "./IMachine.ts";
import { InWords } from "./InWords.ts";
import type { LateFailures } from "./LateFailures.ts";
import { Limits } from "./Limits.ts";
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
    private readonly _tries = new Map<ICheck, (string | null)[]>();

    /** The last check that shared an app, or undefined after one that failed. */
    private _lastSharing: string | undefined;

    /** The number of starts of the app for the first tries. */
    private _startCount = 0;

    /** The number of inputs that the checks sent again. */
    private _repeatedInputs = 0;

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

    /** How often a check sent input again that a window drag or a dialog of the system lost. */
    public get RepeatedInputs(): number {
        return this._repeatedInputs;
    }

    /** Runs the checks, and gives the tries of each. */
    public async Run(checks: readonly ICheck[]): Promise<readonly ICheckResult[]> {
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

        for (const check of checks.flatMap(failed => Array.from({ length: MostTries - 1 }, () => failed))) {
            if (this._tries.get(check)?.at(-1) !== null) {
                await this.RunAlone(check);
            }
        }

        return checks.map(check => ({ Name: check.Name, Tries: this._tries.get(check) ?? [] }));
    }

    /** Runs the checks without input, some at once. */
    private async RunTogether(checks: readonly ICheck[]): Promise<void> {
        const left = checks.values();
        await Promise.all(Array.from({ length: _togetherCount }, async () => {
            for (const check of left) {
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
            const stage = new Stage(this._machine, this._madeUpFiles, false, shared);
            await this.Try(check, stage, shared);
            this._startCount += stage.StartCount;

            if (this._tries.get(check)?.at(-1) !== null) {
                await this.StartAnew(check, shared);
            }
        }

        await shared.Close();
        this._startCount += shared.StartCount;
    }

    /** Runs the check while no other one runs. */
    private async RunAlone(check: ICheck): Promise<void> {
        const shared = this.NewShared();
        const stage = check.Kind === "Apart" ? new Stage(this._machine, this._madeUpFiles, true)
            : new Stage(this._machine, this._madeUpFiles, false, shared);
        await this.Try(check, stage, shared);
        await this.StartAnew(check, shared);
    }

    /** An app for checks that share one. An error that it logs between two checks belongs to the first of them. */
    private NewShared(): SharedApp {
        this._lastSharing = undefined;
        return new SharedApp(() => new Stage(this._machine, this._madeUpFiles, false), problem => {
            if (this._lastSharing === undefined) {
                console.log(`After a check that failed, ${problem}`);
            } else {
                this._late.Add(this._lastSharing, problem);
            }
        });
    }

    /** Closes the app that the check shared and makes the screen as new. */
    private async StartAnew(check: ICheck, shared: SharedApp): Promise<void> {
        try {
            await shared.Close();
            await this._machine.Renew();
        } catch (error: unknown) {
            this._late.Add(check.Name, `no new screen after it: ${InWords(error)}`);
        }
    }

    /**
     * Runs the check once on the stage, ends its apps, and notes what became of it. What the apps did wrong without a
     * failure of the check is a late failure, for which the check does not run again. After a check that failed on a
     * shared app, it is one too, because it can come from the check before.
     */
    private async Try(check: ICheck, stage: Stage, shared?: SharedApp): Promise<void> {
        const before = this._lastSharing;
        const start = performance.now();
        let failure = await Within(_checkLimit, "the whole check", this._late.Follow(check.Name, () =>
            check.Run(stage))).then(() => null, (error: unknown) => InWords(error));

        if (failure !== null) {
            failure += `\nThe last states and inputs:\n${shared?.History ?? ""}${stage.History}`;
        }

        const time = Math.round(performance.now() - start);
        const ofShared = shared?.Problems(check.LoggedErrors) ?? [];
        const problems = [
            ...await Within(Limits.Load, "the end of the apps", stage.Close(check.LoggedErrors)).catch(
                (error: unknown) => [InWords(error)]),
            ...ofShared,
        ];
        this._tries.get(check)?.push(failure);
        this._repeatedInputs += stage.RepeatedInputs;
        this._lastSharing = failure === null ? check.Name : undefined;
        console.log(`${failure === null ? "passed" : "FAILED"} in ${String(time)} ms: ${check.Name}`);

        if (failure === null) {
            problems.forEach(problem => {
                this._late.Add(check.Name, problem);
            });
        } else {
            console.log([failure, ...problems].join("\n"));

            if (before !== undefined) {
                ofShared.forEach(problem => {
                    this._late.Add(`${before}, or of ${check.Name}`, problem);
                });
            }
        }
    }
}