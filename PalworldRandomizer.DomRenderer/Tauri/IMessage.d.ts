import type { LocalizedText } from "../UI/Texts/LocalizedText.ts";

/** The message that the user sees when the app cannot go on. */
export interface IMessage {
    /** Shows the heading and the text until the user closes them, which ends the app. */
    Show(heading: LocalizedText, text: LocalizedText): void;
}