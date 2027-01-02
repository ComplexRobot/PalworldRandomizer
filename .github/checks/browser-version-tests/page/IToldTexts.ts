import type { Toast } from "../driver/Toast.ts";

/** What the app told since the last look, also what is gone again. */
export interface IToldTexts {
    /** Each text of the status of the game files. */
    Statuses: string[];

    /** Each toast. */
    Toasts: Toast[];
}