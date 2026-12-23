import type { IDotNetSetup } from "../UI/Host/IDotNetSetup.js";

/** Where the app's program gets its .NET from. */
export interface IDotNetSource extends IDotNetSetup {
    /**
     * The whole paths of the folders to try for .NET, in their order, with null for the places in which the launcher of
     * a .NET program looks by itself. The app installs .NET when a caller asks for more folders than it has.
     */
    Candidates(): AsyncIterable<string | null>;

    /** Notes that the program runs on the last one of the folders. */
    Fits(): void;
}