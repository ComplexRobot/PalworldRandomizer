/** What the host offers for the choice of the game files, which stays the same. */
export interface IFileOffers {
    /** Whether the user can type a path. */
    readonly TypedPaths: boolean;

    /** Whether Setup needs a switch by which the dialog shows all files. */
    readonly AllFilesSwitch: boolean;

    /** Whether a second dialog opens files that the host cannot keep. */
    readonly UnkeptFiles: boolean;

    /** Whether .NET can test the files and load the game data from them. */
    readonly Tests: boolean;
}