/** The event of the document that calls the page in use to take the focus. */
const _focusCall = "pagefocuscall";

/** The event of an element that scrolls and now shows other content from its top. */
const _newContent = "pagenewcontent";

/** Calls the page in use to take the focus, because what had it lost it. */
export function CallPageToFocus(): void {
    document.dispatchEvent(new window.Event(_focusCall));
}

/** Hands each of these calls to the page in use, until the returned call. */
export function WatchFocusCalls(take: () => void): () => void {
    document.addEventListener(_focusCall, take);
    return () => {
        document.removeEventListener(_focusCall, take);
    };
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

    page.addEventListener(_newContent, TakeScroller);
    return () => {
        page.removeEventListener(_newContent, TakeScroller);
    };
}