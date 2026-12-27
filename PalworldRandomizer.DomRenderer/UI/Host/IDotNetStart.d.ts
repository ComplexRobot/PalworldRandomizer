import type { DotNetStartState } from "./DotNetStartState.js";

/** The start of .NET by a host that loads it into the page after the UI shows. */
export interface IDotNetStart {
    /**
     * Calls changed with the state of the start, now and after each change of it. Returns a function that ends the
     * calls.
     */
    Watch(changed: (state: DotNetStartState) => void): () => void;
}