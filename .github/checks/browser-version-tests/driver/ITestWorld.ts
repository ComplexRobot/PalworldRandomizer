import type { AppToasts } from "./AppToasts.ts";
import type { Clock } from "./Clock.ts";
import type { ErrorLog } from "./ErrorLog.ts";
import type { GameFolder } from "./GameFolder.ts";
import type { Publication } from "./Publication.ts";
import type { Setup } from "./Setup.ts";
import type { Visit } from "./Visit.ts";

/** What a test acts on. */
export interface ITestWorld {
    /** The page. */
    readonly Visit: Visit;

    /** The time of the page. */
    readonly Clock: Clock;

    /** Setup, where the user chooses the game files. */
    readonly Setup: Setup;

    /** The toasts. */
    readonly Toasts: AppToasts;

    /** The error log. */
    readonly Log: ErrorLog;

    /** The server of the app. */
    readonly Server: Publication;

    /** The game files. */
    readonly Files: GameFolder;
}