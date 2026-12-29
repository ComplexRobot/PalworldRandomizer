import type { IDescriptionButtonWords } from "./IDescriptionButtonWords.ts";

/** The texts of a row of the settings. */
export interface IRowTexts {
    /** The name of the row, as the user reads it. */
    readonly Label: string;

    /** What the settings of the row do. */
    readonly Description: string;

    /** The words of the button that a long description has. */
    readonly ButtonWords: IDescriptionButtonWords;
}