import type { ICheckResult } from "../../test-report/ICheckResult.ts";
import { MostTries } from "../../test-report/MostTries.ts";
import { Within } from "../driver/Waits.ts";
import type { ISafariCheck } from "./ISafariCheck.ts";
import type { SafariStage } from "./SafariStage.ts";

/** The most milliseconds that a try of a check may take. */
const _checkLimit = 120_000;

/** Runs the checks in Safari one after another. A check that failed runs again on a new page. */
export class SafariRunner {
    /** Opens a stage for a try. */
    private readonly _openStage: () => SafariStage;

    /** How often the first tries loaded the app. */
    private _pageCount = 0;

    /** How often the checks repeated input to a dialog. */
    private _repeatCount = 0;

    /** Runs each try on a stage of its own. */
    public constructor(openStage: () => SafariStage) {
        this._openStage = openStage;
    }

    /** How often the first tries loaded the app. */
    public get PageCount(): number {
        return this._pageCount;
    }

    /** How often the checks repeated input to a dialog. */
    public get RepeatCount(): number {
        return this._repeatCount;
    }

    /** Runs the checks, and gives the tries of each. */
    public async Run(checks: readonly ISafariCheck[]): Promise<readonly ICheckResult[]> {
        const results: (ICheckResult & { readonly Tries: (string | null)[] })[] = [];

        for (const check of checks) {
            const tries = [await this.Try(check, true)];

            while (tries.at(-1) !== null && tries.length < MostTries) {
                tries.push(await this.Try(check, false));
            }

            results.push({ Name: check.Name, Tries: tries });
        }

        return results;
    }

    /** Runs the check once, and gives null or why it failed. */
    private async Try(check: ISafariCheck, isFirst: boolean): Promise<string | null> {
        const start = performance.now();
        const stage = this._openStage();
        const failure = await Within(_checkLimit, "the whole check", check.Run(stage)).then(() => null,
            (error: unknown) => `${String(error)}\nThe last inputs, dialogs and faults:\n${stage.Browser.History}`);
        const time = Math.round(performance.now() - start);
        console.log(`${failure ?? "passed"}\nin ${String(time)} ms: ${check.Name}`);
        this._repeatCount += stage.RepeatCount;
        this._pageCount += isFirst ? stage.PageCount : 0;
        stage.Close();
        return failure;
    }
}