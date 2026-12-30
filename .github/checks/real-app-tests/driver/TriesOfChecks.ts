import type { ICheckResult } from "../../test-report/ICheckResult.ts";
import { MostTries } from "../../test-report/MostTries.ts";
import { CheckTry } from "./CheckTry.ts";

/** The tries of the checks of a part. A late failure can still spoil the try of a check that passed. */
export class TriesOfChecks<Check extends Readonly<{ Name: string }>> {
    /** The tries of each check so far. */
    private readonly _tries: ReadonlyMap<Check, CheckTry[]>;

    /** Holds the checks, none of which has a try yet. */
    public constructor(checks: readonly Check[]) {
        this._tries = new Map(checks.map(check => [check, []]));
    }

    /** The first check whose last try failed and which may run again, or undefined. */
    public get ToRepeat(): Check | undefined {
        const [check] = [...this._tries].find(([, tries]) =>
            tries.length > 0 && tries.length < MostTries && tries.at(-1)?.Outcome !== null) ?? [];
        return check;
    }

    /** What became of each check. */
    public get Results(): readonly ICheckResult[] {
        return [...this._tries].map(([{ Name: name }, tries]) =>
            ({ Name: name, Tries: tries.map(attempt => attempt.Outcome) }));
    }

    /** Begins a try of the check. */
    public Begin(check: Check): CheckTry {
        const attempt = new CheckTry(check.Name);
        this._tries.get(check)?.push(attempt);
        return attempt;
    }
}