import { act } from "@testing-library/react";
import type { IHostWindow } from "./IHostWindow.js";

/** A state of a window that the test tells the UI. */
export class TestWatch {
    /** What gets the state. */
    private readonly _watchers = new Set<(state: boolean) => void>();

    /** Watches the state until the returned call, as a member of the window of a host does. */
    public readonly Watch: IHostWindow["WatchMaximized"] = changed => {
        this._watchers.add(changed);
        return () => {
            this._watchers.delete(changed);
        };
    };

    /** The number of watches that have not ended. */
    public get Count(): number {
        return this._watchers.size;
    }

    /** Tells each watch the state, and React draws what follows from it. */
    public Tell(state: boolean): void {
        act(() => {
            this._watchers.forEach(changed => {
                changed(state);
            });
        });
    }
}