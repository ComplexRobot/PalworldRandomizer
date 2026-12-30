import type { PageMessage } from "../PageMessage.ts";

/** The way from the page to the driver of the app. */
export interface IDriverLink {
    /** Hands the message to the driver and settles with its reply. */
    Send(message: PageMessage): Promise<unknown>;
}