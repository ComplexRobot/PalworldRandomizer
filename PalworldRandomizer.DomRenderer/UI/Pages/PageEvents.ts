import { WatchEvents } from "../Shared/WatchEvents.ts";

/** The event of the document that tells that no control has the focus. */
const _freeFocus = "pagefreefocus";

/** Tells that no control has the focus. The page in use then takes it. */
export function TellFreeFocus(): void {
    document.dispatchEvent(new window.Event(_freeFocus));
}

/** Calls the function each time that no control has the focus any more, until the returned call. */
export function WatchFreeFocus(take: () => void): () => void {
    return WatchEvents(document, _freeFocus, take);
}