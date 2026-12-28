import { WatchEvents } from "./WatchEvents.ts";

/** The event of the document that tells that the drag of a number starts in a box without the focus. */
const _otherDrag = "numberotherdrag";

/**
 * Tells the other number boxes that the drag of the number in the box starts. Only the box with the focus can hold an
 * unfinished entry, because an entry counts once the user leaves its box. So a box with the focus has nobody to tell.
 */
export function TellNumberDrag(box: Element): void {
    if (document.activeElement !== box) {
        document.dispatchEvent(new window.Event(_otherDrag));
    }
}

/** Calls the function each time that TellNumberDrag has someone to tell, until the returned call. */
export function WatchNumberDrags(take: () => void): () => void {
    return WatchEvents(document, _otherDrag, take);
}