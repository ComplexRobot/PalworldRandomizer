/** What a toast tells the user. */
export interface IToastContent {
    /** The title of the toast. */
    readonly Title: string;

    /** The text below the title. */
    readonly Text: string;

    /** Whether the toast stays until the user closes it. */
    readonly Important: boolean;
}