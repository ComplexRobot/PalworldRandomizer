import type { IDescriptionLinkWords } from "./IDescriptionLinkWords.ts";

/** The texts of a row of the settings and whether it is disabled. */
export interface IRowLook {
    /** The name of the row, as the user reads it. */
    readonly Label: string;

    /** What the settings of the row do. */
    readonly Description: string;

    /** The words of the link that a long description has. */
    readonly LinkWords: IDescriptionLinkWords;

    /**
     * Whether the settings of the row have no effect now, so that it is gray and every control in it is disabled.
     * Without this member the row is not disabled.
     */
    readonly IsDisabled?: boolean;
}