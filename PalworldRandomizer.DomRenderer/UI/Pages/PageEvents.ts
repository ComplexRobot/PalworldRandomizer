import { WatchEvents } from "../Shared/WatchEvents.ts";

/** The event of the document that tells that no control has the focus. */
const _freeFocus = "pagefreefocus";

/** The event of an element that scrolls and now shows other content from its top. */
const _newContent = "pagenewcontent";

/** Tells that no control has the focus. The page in use then takes it. */
export function TellFreeFocus(): void {
    document.dispatchEvent(new window.Event(_freeFocus));
}

/** Calls the function each time that no control has the focus any more, until the returned call. */
export function WatchFreeFocus(take: () => void): () => void {
    return WatchEvents(document, _freeFocus, take);
}

/** Tells the page around the element, which scrolls, that the element now shows other content from its top. */
export function TellNewContent(scroller: HTMLElement): void {
    scroller.dispatchEvent(new window.Event(_newContent, { bubbles: true }));
}

/** Hands over each element in the page that shows other content from its top, until the returned call. */
export function WatchNewContent(page: HTMLElement, take: (scroller: Element) => void): () => void {
    /** Hands over the element of the event. */
    function TakeScroller(event: Event): void {
        if (event.target instanceof Element) {
            take(event.target);
        }
    }

    return WatchEvents(page, _newContent, TakeScroller);
}