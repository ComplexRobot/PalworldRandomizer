import type { ICheckResult } from "../../test-report/ICheckResult.ts";
import { MostTries } from "../../test-report/MostTries.ts";
import { LateFailures } from "../driver/LateFailures.ts";
import { Within } from "../driver/Waits.ts";
import type { ISafariCheck } from "./ISafariCheck.ts";
import type { SafariMachine } from "./SafariMachine.ts";
import { SafariStage } from "./SafariStage.ts";

/** The most milliseconds that a try of a check may take. */
const _checkLimit = 120_000;

/** Runs the checks in Safari one after another. A check that failed runs again on a new page. */
export class SafariRunner {
    /** The Mac with Safari. */
    private readonly _machine: SafariMachine;

    /** The folder with the made-up files of the game. */
    private readonly _madeUpFiles: string;

    /** The failures that no try caught. */
    private readonly _late = new LateFailures();

    /** How many faults of the pages the runner looked at. */
    private _faultCount = 0;

    /** The check before, whose page stays open until the next one opens its own. */
    private _before: ISafariCheck | undefined;

    /** The number of the last page of the check before. */
    private _lastPage = 0;

    /** How often the first tries loaded the app. */
    private _pageCount = 0;

    /** How often the checks repeated input to a dialog. */
    private _repeatCount = 0;

    /** Runs on the machine with the files in the folder. */
    public constructor(machine: SafariMachine, madeUpFiles: string) {
        this._machine = machine;
        this._madeUpFiles = madeUpFiles;
    }

    /** How often the first tries loaded the app. */
    public get PageCount(): number {
        return this._pageCount;
    }

    /** How often the checks repeated input to a dialog. */
    public get RepeatCount(): number {
        return this._repeatCount;
    }

    /** Runs the checks, and gives the tries of each and the failures that no try caught. */
    public async Run(checks: readonly ISafariCheck[]): Promise<readonly ICheckResult[]> {
        const results: (ICheckResult & { readonly Tries: (string | null)[] })[] = [];

        for (const check of checks) {
            const tries = [await this.Try(check, true)];

            while (tries.at(-1) !== null && tries.length < MostTries) {
                tries.push(await this.Try(check, false)
                    .catch((error: unknown) => `The retry broke off: ${String(error)}`));
            }

            results.push({ Name: check.Name, Tries: tries });
        }

        // Whatever the last page still told is here once it answers.
        await this._machine.Browser.Settle();
        this.NoteFaults(checks.at(-1));
        return [...results, ...await this._late.Results()];
    }

    /**
     * Fails the part when a page told an error since the last look that its check does not expect. A page of the check
     * before can tell one until the first page of this check opens.
     */
    private NoteFaults(check: ISafariCheck | undefined): void {
        const faults = this._machine.Link.Faults.slice(this._faultCount);
        this._faultCount += faults.length;

        for (const { Page: page, Text: text } of faults) {
            const source = page > this._lastPage ? check : this._before;

            if (!(source?.ExpectedErrors ?? []).some(error => error.test(text))) {
                this._late.Add(source?.Name ?? "The start of Safari",
                    `The page told an error that the check does not expect:\n${text}`);
            }
        }

        this._before = check;
        this._lastPage = this._machine.Link.PageCount;
    }

    /** Runs the check once, and gives null or why it failed. */
    private async Try(check: ISafariCheck, isFirst: boolean): Promise<string | null> {
        const start = performance.now();
        const stage = new SafariStage(this._machine, this._madeUpFiles);
        const failure = await Within(_checkLimit, "the whole check",
            this._late.During(check.Name, () => check.Run(stage))).then(() => null,
            (error: unknown) => `${String(error)}\nThe last inputs, dialogs and faults:\n${stage.Browser.History}`);
        const time = Math.round(performance.now() - start);
        console.log(`${failure === null ? "passed" : "FAILED"} in ${String(time)} ms: ${check.Name}`);
        this._repeatCount += stage.RepeatCount;
        this._pageCount += isFirst ? stage.PageCount : 0;
        stage.Close();

        if (failure !== null) {
            console.log(failure);
            await this._machine.Renew();
        }

        // Also after a failure, because the error can come from the check before.
        this.NoteFaults(check);

        return failure;
    }
}