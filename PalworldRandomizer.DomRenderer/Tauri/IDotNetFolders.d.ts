import type { IDotNetFile } from "./IDotNetFile.js";
import type { IInstalledDotNet } from "./IInstalledDotNet.js";

/** The folders in the app's data folder with a .NET that the app installed. */
export interface IDotNetFolders {
    /**
     * Each .NET that the app saved to its end, the newest patch first. One whose folder cannot be read has a fault and
     * comes last. Throws when the folder around them cannot be read.
     */
    Complete(): Promise<readonly IInstalledDotNet[]>;

    /** Saves the files in a new folder. Throws a DotNetSetupError when that fails. */
    Add(files: readonly IDotNetFile[]): Promise<IInstalledDotNet>;

    /**
     * The first file of the .NET that is missing, unreadable or other than the app saved it, and why, or null when none
     * is.
     */
    DamageOf(dotNet: IInstalledDotNet): Promise<string | null>;

    /** Whether the version is a newer patch than each complete .NET. */
    Lacks(version: string): Promise<boolean>;

    /** Whether the app noted within the last day that it looked for a newer patch. */
    LookedToday(): Promise<boolean>;

    /** Notes that the app looked for a newer patch now. */
    NoteLook(): Promise<void>;
}