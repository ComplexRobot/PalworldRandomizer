/**
 * What a host hands the renderer: the calls that carry the messages of the renderer to presentation and the sink of the
 * errors that the renderer met. Holds only standard types.
 */
export interface IHostBridge {
    /** Hands presentation the text of a report message. */
    Send(message: string): void;

    /** Hands presentation the text of a query message and returns the text of its decision in the same call. */
    Ask(message: string): string;

    /** Takes an error of an update or of a script of the page, such as the InvalidMessageError of an update. */
    Fail(error: unknown): void;
}

/** Applies the update in the text of an update message to the page. */
export type ApplyUpdate = (message: string) => void;

/** Starts the renderer in the document with the host's bridge and returns the call that applies each update. */
export type RendererStart = (document: Document, bridge: IHostBridge) => ApplyUpdate;