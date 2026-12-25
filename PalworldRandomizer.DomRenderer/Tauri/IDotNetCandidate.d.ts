import type { IInstalledDotNet } from "./IInstalledDotNet.js";

/** A .NET with which the app's program can start. */
export interface IDotNetCandidate {
    /** The .NET that the app installed, or null for one that the launcher of the program finds by itself. */
    readonly Installed: IInstalledDotNet | null;

    /**
     * The whole paths of the marks of each .NET that the app installed and no longer needs once the program runs on
     * this one, and the files of the program of other versions. The program removes those that no other process uses.
     */
    readonly Unneeded: readonly string[];
}