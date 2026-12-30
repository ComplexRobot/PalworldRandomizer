/** What to call after each change of something, such as the windows of an app. */
export class Listeners {
    /** The calls. */
    private readonly _calls = new Set<() => void>();

    /** Calls the listener after each change until the returned call. */
    public Follow(listener: () => void): () => void {
        this._calls.add(listener);
        return () => {
            this._calls.delete(listener);
        };
    }

    /** Tells each listener of a change. */
    public Tell(): void {
        this._calls.forEach(call => {
            call();
        });
    }
}