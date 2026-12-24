/** A .NET that the app installed. */
export interface IInstalledDotNet {
    /** The folder that holds it, as a path in the app's data folder. */
    readonly Folder: string;

    /** The whole path of the folder. */
    readonly Path: string;

    /** The whole path of the file that marks the folder as complete. */
    readonly Mark: string;

    /** The version, or an empty text when the folder holds no runtime or cannot be read. */
    readonly Version: string;

    /** Why the folder cannot be read. Absent when it can. */
    readonly Fault?: string;
}