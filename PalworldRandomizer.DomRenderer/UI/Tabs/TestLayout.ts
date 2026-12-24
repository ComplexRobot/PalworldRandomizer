/** An observer of a page without a layout, whose elements never change their size. */
function IdleObserver(): Pick<ResizeObserver, "observe" | "disconnect"> {
    return { observe: () => undefined, disconnect: () => undefined };
}

/** Gives the page what jsdom lacks, since it lays nothing out, and what the tab strip and the page area call. */
export function AddLayout(): void {
    Object.defineProperty(globalThis, "ResizeObserver", { value: IdleObserver, configurable: true });
    Object.defineProperty(Element.prototype, "scrollIntoView",
        { value: () => undefined, configurable: true, writable: true });
}