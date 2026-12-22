import type { IToast } from "./IToast.ts";

/** The state of the toasts. */
export interface IToastState {
    /** The toasts on the screen, oldest first. */
    readonly Toasts: readonly IToast[];

    /** The number that the next toast gets. */
    readonly NextId: number;
}