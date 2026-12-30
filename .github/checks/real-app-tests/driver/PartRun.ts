import type { ICheckResult } from "../../test-report/ICheckResult.ts";
import type { IPartReport } from "../../test-report/IPartReport.ts";
import { MostTries } from "../../test-report/MostTries.ts";
import { InWords } from "./InWords.ts";
import type { IPartPlan } from "./IPartPlan.ts";
import type { IPartRunner } from "./IPartRunner.ts";
import type { LateFailures } from "./LateFailures.ts";

/** What PartRun needs of a machine. */
export interface IClosable {
    /** What the machine did beside its orders so that the checks could go on, for the summary. */
    readonly Notes: readonly string[];

    /** Ends the programs of the driver. */
    Close(): void;
}

/** One run of a part, which opens the machine and runs the checks there. Its report can come before its end. */
export class PartRun<Machine extends IClosable, Check> {
    /** The checks, and what opens the machine and runs them there. */
    private readonly _plan: IPartPlan<Machine, Check>;

    /** Takes what fails after a check or beside it. */
    private readonly _late: LateFailures;

    /** The tries to open the machine so far. */
    private readonly _openings: (string | null)[] = [];

    /** The machine, once it is open. */
    private _machine: Machine | null = null;

    /** What runs the checks, once the machine is open. */
    private _runner: IPartRunner<Check> | null = null;

    /** Whether nothing else starts. */
    private _isOver = false;

    /** Opens no machine yet. */
    public constructor(plan: IPartPlan<Machine, Check>, late: LateFailures) {
        this._plan = plan;
        this._late = late;
    }

    /** Opens the machine, which has as many tries as a check, and runs the checks. */
    public async Run(): Promise<void> {
        while (this._machine === null && this._openings.length < MostTries && !this._isOver) {
            await this.TryToOpen();
        }

        if (this._machine !== null && !this._isOver) {
            this._runner = this._plan.RunnerOn(this._machine, this._late);
            await this._runner.Run(this._plan.Checks);
        }
    }

    /** Starts nothing else from now on. */
    public Stop(): void {
        this._isOver = true;
        this._runner?.Stop();
    }

    /** What the part of the name did so far. */
    public Report(part: string): IPartReport {
        const opening: ICheckResult = { Name: "The screen for the apps opens", Tries: this._openings };
        const isOpen = this._runner !== null && this._openings.length === 1;
        const repeats = this._runner?.RepeatedInputs ?? [];
        return {
            Part: part,
            Checks: [...isOpen ? [] : [opening], ...this._runner?.Results ?? [], ...this._late.Take()],
            Starts: this._runner?.StartCount ?? 0,
            StartLimit: this._plan.StartLimit,
            RepeatedInputs: repeats.length,
            Notes: [...repeats, ...this._machine?.Notes ?? []],
        };
    }

    /** Closes the machine. */
    public Close(): void {
        this._machine?.Close();
    }

    /** Opens the machine, or notes why it did not open. */
    private async TryToOpen(): Promise<void> {
        try {
            this._machine = await this._plan.Open();
            this._openings.push(null);
        } catch (error: unknown) {
            const problem = InWords(error);
            console.log(`The screen for the apps did not open: ${problem}`);
            this._openings.push(problem);
        }
    }
}