import type { IPartRunner } from "./IPartRunner.ts";
import type { LateFailures } from "./LateFailures.ts";

/** What a part of the tests needs for its run. */
export interface IPartPlan<Machine, Check> {
    /** The checks. */
    readonly Checks: readonly Check[];

    /** The most starts of the app, or loads of its page, for the first tries. */
    readonly StartLimit: number;

    /** Opens the machine. */
    Open(): Promise<Machine>;

    /** Gives what runs the checks on the machine and takes what fails after a check or beside it. */
    RunnerOn(machine: Machine, late: LateFailures): IPartRunner<Check>;
}