import type { PageMessage } from "../PageMessage.ts";

/** The way from the page to the driver of the app. */
export interface IDriverLink {
    /** Gives what the driver tells at the start of the page. */
    Start(): Promise<unknown>;

    /** Hands the message to the driver and settles with its reply. */
    Send(message: PageMessage): Promise<unknown>;
}