import type { IDotNetSetup } from "../UI/Host/IDotNetSetup.js";
import type { IDotNetCandidate } from "./IDotNetCandidate.js";

/** Where the app's program gets its .NET from. */
export interface IDotNetSource extends IDotNetSetup {
    /**
     * Each .NET to try, in the order to try them. The app installs one when a caller asks for more than it has. To ask
     * for one more tells that the program does not start with the one before.
     */
    Candidates(): AsyncIterable<IDotNetCandidate>;

    /** Notes that the program runs on the last one of them. */
    Fits(): void;

    /**
     * Whether the app installed the .NET and a file of it is missing or changed since. Gives a damaged one to no later
     * caller.
     */
    IsDamaged(dotNet: IDotNetCandidate): Promise<boolean>;
}