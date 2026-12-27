/** The functions that follow the states of something. */
export class Watchers<State> {
    /** Each function. */
    private readonly _watchers = new Set<(state: State) => void>();

    /** Hands the function each state from now on, until the returned call. */
    public Add(changed: (state: State) => void): () => void {
        this._watchers.add(changed);
        return () => {
            this._watchers.delete(changed);
        };
    }

    /** Tells each function the state. */
    public Tell(state: State): void {
        this._watchers.forEach(changed => {
            changed(state);
        });
    }
}