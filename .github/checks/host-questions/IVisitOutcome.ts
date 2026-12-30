import type { IStartOutcome } from "./IStartOutcome.ts";
import type { PageMessage } from "./PageMessage.ts";

/** What one visit of the page brought. */
export interface IVisitOutcome extends Pick<IStartOutcome, "Entries" | "Late"> {
    /** The last message of the page, or why it sent none. */
    readonly Last: PageMessage | string;
}