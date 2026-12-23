import type { IDotNetFile } from "./IDotNetFile.js";

/** The folders in the app's data folder with a .NET that the app installed. */
export interface IDotNetFolders {
    /** The whole paths of the folders with a complete .NET. */
    Complete(): Promise<readonly string[]>;

    /** Saves the files in a new folder and returns its whole path. Throws a DotNetSetupError when that fails. */
    Add(files: readonly IDotNetFile[]): Promise<string>;
}