import type { DotNetAccess } from "./DotNetAccess.js";

/** What learns from the host whether .NET runs and what it tells. */
export interface IDotNetListener<OpenFile> {
    /**
     * Notes that .NET runs and takes these calls, or why it takes none. Does nothing when the host noted the same
     * before.
     */
    NoteDotNet(dotNet: DotNetAccess<OpenFile>): void;

    /** Takes a message of .NET. */
    Take(message: string): void;
}