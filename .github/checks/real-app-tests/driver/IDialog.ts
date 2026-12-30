/** A dialog or a message of the system that the app shows, as the probe tells it. */
export interface IDialog {
    /** The title. */
    readonly Title: string;

    /** What a message says, empty for a dialog that chooses a file. */
    readonly Text: string;

    /** Whether the dialog has the keys, and on Windows whether its box for the name has them. */
    readonly HasKeys: boolean;

    /** The folder whose files the dialog shows, or null when it shows none. */
    readonly Folder: string | null;

    /** The file that Enter would choose, or null for none. */
    readonly File: string | null;
}