import type { Deed } from "../Deed.ts";

/** What does the deeds of the user and the system around the host. */
export interface IHand {
    /** The start of the path of each file, which ends with the separator. It is empty in a browser. */
    readonly Folder: string;

    /** Does the deed. Settles with whether that was possible without the hand of a user. */
    Do(deed: Deed): Promise<boolean>;

    /** The entries that the error log got since the app started, each without its time. */
    ReadLog(): Promise<readonly string[]>;
}