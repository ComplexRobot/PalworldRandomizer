import type { IToastCommands } from "../../../../PalworldRandomizer.DomRenderer/UI/Toasts/IToastCommands.ts";
import type { IToastState } from "../../../../PalworldRandomizer.DomRenderer/UI/Toasts/IToastState.ts";

/** The state without a toast. */
const _none: IToastState = { Toasts: [], NextId: 0 };

/** The toasts of a page that shows none. */
export class NoToasts implements IToastCommands {
    /** No toasts, which stays so. */
    public readonly State: IToastCommands["State"] = {
        getState: () => _none, getInitialState: () => _none, subscribe: () => () => undefined,
    };

    /** Shows nothing. */
    public Show(): number {
        return 0;
    }

    /** Replaces nothing. */
    public Replace(): void {
        this.Close();
    }

    /** Closes nothing. */
    public Close(): void {
        this.Show();
    }
}