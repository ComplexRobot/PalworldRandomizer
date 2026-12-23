import type { StoreApi } from "zustand/vanilla";
import type { IToastContent } from "./IToastContent.ts";
import type { IToastState } from "./IToastState.ts";

/** The toasts of the window, as components follow them, and what the app and the user can do to them. */
export interface IToastCommands {
    /** The state of the toasts, which only the commands change. */
    readonly State: Pick<StoreApi<IToastState>, "getState" | "getInitialState" | "subscribe">;

    /** Shows a toast below the others and returns its number. */
    Show(content: IToastContent): number;

    /** Gives the toast of the number other content in its place, or does nothing when it is closed already. */
    Replace(id: number, content: IToastContent): void;

    /** Closes the toast of the number, or does nothing when it is closed already. */
    Close(id: number): void;
}