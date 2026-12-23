import type { IDotNetFile } from "./IDotNetFile.js";

/** The folders in the app's data folder with a .NET that the app installed. */
export interface IDotNetFolders {
    /** The whole paths of the folders with a complete .NET, the newest patch first. */
    Complete(): Promise<readonly string[]>;

    /** Saves the files in a new folder and returns its whole path. Throws a DotNetSetupError when that fails. */
    Add(files: readonly IDotNetFile[]): Promise<string>;

    /** Whether the version is a newer patch than each complete .NET. */
    Lacks(version: string): Promise<boolean>;

    /** Whether the app noted within the last day that it looked for a newer patch. */
    LookedToday(): Promise<boolean>;

    /** Notes that the app looked for a newer patch now. */
    NoteLook(): Promise<void>;
}