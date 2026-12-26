import type { DotNetFailure } from "./DotNetFailure.js";

/** How far an installation of .NET is. */
export type DotNetState = {
    /** The app is installing .NET. */
    readonly Kind: "Installing";

    /** The part of the download that arrived, in percent, or null while the app does other work or knows no size. */
    readonly Percent: number | null;
} | {
    /** The app installed .NET. */
    readonly Kind: "Installed";
} | {
    /** The installation failed and waits for another try. */
    readonly Kind: "Failed";

    /** Why it failed. */
    readonly Reason: DotNetFailure;
} | {
    /** The app's program did not start after the installation, or it ended, as another toast tells the user. */
    readonly Kind: "ProgramFailed";
};