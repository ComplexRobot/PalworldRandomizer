import type { ICheckResult } from "../../test-report/ICheckResult.ts";
import { MostTries } from "../../test-report/MostTries.ts";
import type { ICheck } from "./ICheck.ts";
import type { IMachine } from "./IMachine.ts";
import { LateFailures } from "./LateFailures.ts";
import { SharedApp } from "./SharedApp.ts";
import { Stage } from "./Stage.ts";
import { Within } from "./Waits.ts";

/** The most milliseconds that a try of a check may take. */
const _checkLimit = 90_000;

/** How many checks without input run at once. */
const _togetherCount = 4;

/** The error with its causes in words. */
function InWords(error: unknown): string {
    const cause = error instanceof Error && error.cause !== undefined ? `\nbecause ${InWords(error.cause)}` : "";
    return `${error instanceof Error ? error.message : String(error)}${cause}`;
}

/** The start of an entry of the error log, which is the time of the error on a line of its own. */
const _entryStart = /^(?=\d{4}-\d\d-\d\d \d\d:\d\d:\d\dZ$)/mu;

/** Runs the checks on a machine. A check that failed runs again alone, from new starts of the app. */
export class CheckRunner {
    /** The machine. */
    private readonly _machine: IMachine;

    /** The folder with the made-up files of the game. */
    private readonly _madeUpFiles: string;

    /** The failures that no try caught. */
    private readonly _late = new LateFailures();

    /** The tries of each check so far. */
    private readonly _tries = new Map<ICheck, (string | null)[]>();

    /** The number of starts of the app for the first tries. */
    private _startCount = 0;

    /** The number of inputs that the checks sent again. */
    private _repeatedInputs = 0;

    /** Runs on the machine with the files in the folder. */
    public constructor(machine: IMachine, madeUpFiles: string) {
        this._machine = machine;
        this._madeUpFiles = madeUpFiles;
    }

    /** How often the app started for the first tries. A start in place of one that a failure spoiled counts too. */
    public get StartCount(): number {
        return this._startCount;
    }

    /** How often a check sent input again that a window drag or a dialog of the system lost. */
    public get RepeatedInputs(): number {
        return this._repeatedInputs;
    }

    /** Runs the checks, and gives the tries of each and the failures that no try caught. */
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
                await this.RunAlone(check).catch((error: unknown) => {
                    this._tries.get(check)?.push(`The retry broke off: ${InWords(error)}`);
                });
            }
        }

        return [...checks.map(check => ({ Name: check.Name, Tries: this._tries.get(check) ?? [] })),
            ...await this._late.Results()];
    }

    /** Runs the checks without input, some at once. */
    private async RunTogether(checks: readonly ICheck[]): Promise<void> {
        const left = checks.values();
        await Promise.all(Array.from({ length: _togetherCount }, async () => {
            for (const check of left) {
                const stage = new Stage(this._machine, this._madeUpFiles, true);
                await this.Try(check, stage, () => stage.History);
                this._startCount += stage.StartCount;
            }
        }));
    }

    /** Runs the checks with input one after another. Those that only need a new page share an app. */
    private async RunInTurn(checks: readonly ICheck[]): Promise<void> {
        const shared = new SharedApp(() => new Stage(this._machine, this._madeUpFiles, false));

        // The app can log the error of a check while the next one uses it.
        const expected: RegExp[] = [];
        // The checks that can have caused what the app logged last.
        let users = "";

        for (const check of checks) {
            expected.push(...check.ExpectedErrors ?? []);
            const stage = new Stage(this._machine, this._madeUpFiles, false, shared);
            await this.Try(check, stage, () => `${shared.History}${stage.History}`);
            this._startCount += stage.StartCount;

            if (this._tries.get(check)?.at(-1) !== null) {
                await shared.Close();
                await this._machine.Renew();
            }

            users = users === "" ? check.Name : `${check.Name}, or the check before: ${users}`;
            this.NoteLog(users, await shared.TakeUnreadLog(), expected);
            users = check.Name;
        }

        await shared.Close();
        this.NoteLog(users, await shared.TakeUnreadLog(), expected);
        this._startCount += shared.StartCount;
    }

    /** Runs the check while no other one runs. */
    private async RunAlone(check: ICheck): Promise<void> {
        const shared = new SharedApp(() => new Stage(this._machine, this._madeUpFiles, false));
        const stage = check.Kind === "Apart" ? new Stage(this._machine, this._madeUpFiles, true)
            : new Stage(this._machine, this._madeUpFiles, false, shared);
        await this.Try(check, stage, () => `${shared.History}${stage.History}`);
        await shared.Close();
        this.NoteLog(check.Name, await shared.TakeUnreadLog(), check.ExpectedErrors);
        await this._machine.Renew();
    }

    /** Fails the part when the log, of which the check read nothing, holds an error other than the expected ones. */
    private NoteLog(name: string, log: string, expected: readonly RegExp[] = []): void {
        const entries = log.split(_entryStart).filter(entry =>
            entry.trim() !== "" && !expected.some(error => error.test(entry)));

        if (entries.length > 0) {
            this._late.Add(name, `The app logged an error that the check does not expect:\n${entries.join("")}`);
        }
    }

    /** Runs the check once on the stage, notes what became of it, and ends its apps. */
    private async Try(check: ICheck, stage: Stage, history: () => string): Promise<void> {
        const start = performance.now();
        const failure = await Within(_checkLimit, "the whole check",
            this._late.During(check.Name, () => check.Run(stage))).then(() => null,
            (error: unknown) => `${InWords(error)}\nThe last states and inputs:\n${history()}`);
        const time = Math.round(performance.now() - start);
        this._tries.get(check)?.push(failure);
        this._repeatedInputs += stage.RepeatedInputs;
        console.log(`${failure === null ? "passed" : "FAILED"} in ${String(time)} ms: ${check.Name}`);

        if (failure !== null) {
            console.log(failure);
        }

        await stage.Close();
        // An app of its own logs for its check alone, so the text of a failure already holds all of it. The log of the
        // shared app can hold an error of the check before, and counts in any case.
        this.NoteLog(check.Name, failure === null ? stage.UnreadLog : "", check.ExpectedErrors);
    }
}