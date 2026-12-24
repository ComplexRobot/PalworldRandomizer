import type { LocalizedText } from "../Texts/LocalizedText.ts";
import type { IToastAction } from "./IToastAction.ts";

/** What a toast tells the user. */
export interface IToastContent {
    /** The title of the toast. */
    readonly Title: LocalizedText;

    /** The text below the title. */
    readonly Text: LocalizedText;

    /** Whether the toast stays until the user closes it and interrupts a screen reader. */
    readonly Important: boolean;

    /**
     * Whether the user needs the toast until the app closes it. It then has no X, and newer toasts do not push it out.
     * Absent when the user can do without.
     */
    readonly StaysOpen?: true;

    /**
     * How far the work is that the toast is about, in percent, or null when that is unknown. A toast with it stays
     * until the app or the user closes it. Absent when the toast is about no work.
     */
    readonly Progress?: number | null;

    /** What the buttons below the text do, in their order. Absent when the toast has none. */
    readonly Actions?: readonly IToastAction[];
}