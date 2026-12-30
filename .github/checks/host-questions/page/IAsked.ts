import type { IUIHost } from "../../../../PalworldRandomizer.DomRenderer/UI/Host/IUIHost.js";
import type { FileSource } from "./FileSource.ts";
import type { IDriverLink } from "./IDriverLink.ts";
import type { IHand } from "./IHand.ts";
import type { PageNotes } from "./PageNotes.ts";

/** The host that gets the questions, with what a question needs beside it. */
export interface IAsked {
    /** The host. */
    readonly Host: IUIHost;

    /** Does the deeds of the user and the system. */
    readonly Hand: IHand;

    /** Gives the files of the questions. */
    readonly Files: FileSource;

    /** What the page of the real host noted since its start, or null for the made-up host. */
    readonly Notes: PageNotes | null;

    /** The way to the driver of the real host, or null for the made-up host. */
    readonly Link: IDriverLink | null;

    /** What the answer to an earlier question left for a later one, by a name that both know. */
    readonly Left: Map<string, unknown>;
}