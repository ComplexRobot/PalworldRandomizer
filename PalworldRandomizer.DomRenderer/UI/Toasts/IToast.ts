import type { IToastContent } from "./IToastContent.ts";

/** A toast on the screen. */
export interface IToast extends IToastContent {
    /** The number of the toast, which no other toast ever gets. */
    readonly Id: number;
}