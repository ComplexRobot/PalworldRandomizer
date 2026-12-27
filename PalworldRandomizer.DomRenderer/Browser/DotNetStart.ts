import type { DotNetStartState } from "../UI/Host/DotNetStartState.js";
import type { IDotNetStart } from "../UI/Host/IDotNetStart.js";

/** The state of the start of .NET, which the host changes and the UI follows. */
export class DotNetStart implements IDotNetStart {
    /** Takes each state. */
    private readonly _watchers = new Set<(state: DotNetStartState) => void>();

    /** The present state. */
    private _state: DotNetStartState = { Kind: "Starting" };

    /**
     * Calls changed with the state of the start, now and after each change of it. Returns a function that ends the
     * calls.
     */
    public Watch(changed: (state: DotNetStartState) => void): () => void {
        this._watchers.add(changed);
        changed(this._state);
        return () => {
            this._watchers.delete(changed);
        };
    }

    /** Keeps the state and tells it. */
    public Change(state: DotNetStartState): void {
        this._state = state;
        this._watchers.forEach(changed => {
            changed(state);
        });
    }
}