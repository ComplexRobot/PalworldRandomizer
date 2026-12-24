import type { Texts } from "./Texts.ts";

/** A text that the UI draws again in the language that the user chooses: the text in the language of the texts. */
export type LocalizedText = (texts: Texts) => string;