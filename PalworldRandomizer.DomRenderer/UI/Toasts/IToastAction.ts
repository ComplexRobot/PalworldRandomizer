import type { LocalizedText } from "../Texts/LocalizedText.ts";

/** What a button of a toast does. */
export interface IToastAction {
    /** The text on the button. */
    readonly Name: LocalizedText;

    /** Does it. */
    Run(): void;
}