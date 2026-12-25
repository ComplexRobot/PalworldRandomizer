/** The attribute of the window that style sheets read, which it has while it can scroll. */
const _canScrollAttribute = "data-can-scroll";

/**
 * Notes on the window whether it can scroll, now and after each change of the size of the window or of its tab strip,
 * until the returned call. It observes no other part, because the note changes the height of the stack of toasts, and a
 * browser reports an error when an observer changes a size that it observes.
 */
export function NoteScrolling(owner: Element, strip: Element): () => void {
    const observer = new ResizeObserver(() => {
        owner.toggleAttribute(_canScrollAttribute, owner.scrollHeight > owner.clientHeight);
    });
    [owner, strip].forEach(element => {
        observer.observe(element);
    });
    return () => {
        observer.disconnect();
    };
}