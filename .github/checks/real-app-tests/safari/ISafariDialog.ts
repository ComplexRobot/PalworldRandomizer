/** What native/Mac/SafariHelper.rs tells of the dialog for a file. */
export interface ISafariDialog {
    /** Whether the box for a path is open over the dialog. */
    readonly HasPathBox: boolean;

    /** Whether the button that takes the file can be pressed. */
    readonly IsReady: boolean;

    /** The name of the file that is chosen in the list, or null for none. */
    readonly File: string | null;
}