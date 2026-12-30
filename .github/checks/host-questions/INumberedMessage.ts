import type { PageMessage } from "./PageMessage.ts";

/** A message of the page of the desktop app, whose reply carries the same number. */
export interface INumberedMessage {
    /** The number. */
    readonly Number: number;

    /** The message, whose form ReadMessage has checked. */
    readonly Message: PageMessage;
}