/** The milliseconds that a test waits in all for details that do not come right, so that it can name each of them. */
const _limit = 2_000;

/** The milliseconds that each detail gets in any case. The step before it waited already. */
const _leastPatience = 100;

/**
 * The small details of one test: a look, a place, a size or a speed, without which the user can still do everything. A
 * runner leaves them out unless its option asks for them, and then fails the test at its end with all that differ.
 */
export class Details {
    /** Whether the test looks at them. */
    private readonly _areAsked: boolean;

    /** Those that differ, with what they show. */
    private readonly _wrong = new Set<string>();

    /** The milliseconds that the test can still wait for details that do not come right. */
    private _patience = _limit;

    /** Takes whether the test looks at them. */
    constructor(areAsked: boolean) {
        this._areAsked = areAsked;
    }

    /** Those that differ, with what they show. */
    get Wrong(): readonly string[] {
        return [...this._wrong];
    }

    /**
     * Does the act and then each look, which gets the milliseconds that it may wait and fails when the detail differs.
     * Leaves both out unless the details are asked for, so no later step may need the act.
     */
    async Look(name: string, act: (() => unknown) | null,
        ...looks: readonly ((milliseconds: number) => Promise<void>)[]): Promise<void> {
        if (!this._areAsked) {
            return;
        }

        await act?.();

        for (const look of looks) {
            const start = performance.now();

            try {
                await look(Math.max(this._patience, _leastPatience));
            } catch (error) {
                this._patience -= performance.now() - start;
                this._wrong.add(`detail: ${name}\n${error instanceof Error ? error.message : String(error)}`);
            }
        }
    }
}