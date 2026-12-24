/** The attribute of the window that style sheets read, which it has while it can scroll. */
const _canScrollAttribute = "data-can-scroll";

/**
 * Notes on the window that holds the strip whether it can scroll, now and after each change of the size of either one,
 * until the returned call.
 */
export function NoteScrolling(strip: HTMLElement): () => void {
    const owner = strip.parentElement;
    const observer = new ResizeObserver(() => {
        owner?.toggleAttribute(_canScrollAttribute, owner.scrollHeight > owner.clientHeight);
    });
    [strip, owner].filter(element => element !== null).forEach(element => {
        observer.observe(element);
    });
    return () => {
        observer.disconnect();
    };
}