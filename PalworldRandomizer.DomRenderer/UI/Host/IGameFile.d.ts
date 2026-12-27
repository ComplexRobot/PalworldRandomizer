/** A file that the user chose for the app. Only the host that made it can read it. */
export interface IGameFile {
    /** The text for the box of the file, which ends with the name of the file: its path, or the name alone. */
    readonly Text: string;
}