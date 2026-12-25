/** Timers that each act once, by the number of what they are for. */
export class Timers {
    /** The timers that are running. */
    private readonly _running = new Map<number, ReturnType<typeof setTimeout>>();

    /** Acts after the milliseconds, in place of what a running timer of the number would have done. */
    public Start(id: number, milliseconds: number, act: () => void): void {
        this.Stop(id);
        this._running.set(id, setTimeout(() => {
            this._running.delete(id);
            act();
        }, milliseconds));
    }

    /** Stops the timer of the number, if one is running. */
    public Stop(id: number): void {
        clearTimeout(this._running.get(id));
        this._running.delete(id);
    }
}