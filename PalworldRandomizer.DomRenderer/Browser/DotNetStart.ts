import type { DotNetStartFailure } from "../UI/Host/DotNetStartFailure.js";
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

    /** Tells that .NET runs, also after an error that did not end its start. */
    public Run(): void {
        this.Change({ Kind: "Running" });
    }

    /**
     * Tells that .NET did not start for the reason, unless an earlier error told so already. The general reason
     * NotStarted gives way to a better one, because .NET can tell its end before the error that caused it.
     */
    public Fail(reason: DotNetStartFailure): void {
        const isBetter = this._state.Kind === "Failed" && this._state.Reason === "NotStarted"
            && reason !== "NotStarted";

        if (this._state.Kind === "Starting" || isBetter) {
            this.Change({ Kind: "Failed", Reason: reason });
        }
    }

    /** Keeps the state and tells it. */
    private Change(state: DotNetStartState): void {
        this._state = state;
        this._watchers.forEach(changed => {
            changed(state);
        });
    }
}