import type { IVisibleParts } from "./IVisibleParts.ts";

/** How far from the visible part an element counts, above and below: as far as this part is high. */
const _margin = "100% 0px";

/** The part of the page that scrolls and holds the element, or null when only the window does. */
function ScrollingPart(element: Element): Element | null {
    const holder = element.parentElement;
    return holder === null || getComputedStyle(holder).overflowY === "auto" ? holder : ScrollingPart(holder);
}

/** Tells of each element that it follows, all in one part of the page that scrolls, whether it is near what shows. */
export class VisibleParts implements IVisibleParts {
    /** The function that takes the changes of each element. */
    private readonly _followers = new Map<Element, (isNear: boolean) => void>();

    /** What the browser tells the changes, from the first element on. */
    private _observer: IntersectionObserver | null = null;

    /** Calls the function soon and after each change, until the returned call. */
    public Follow(element: Element, changed: (isNear: boolean) => void): () => void {
        const observer = this._observer ?? this.Observe(ScrollingPart(element));
        this._followers.set(element, changed);
        observer.observe(element);
        return () => {
            observer.unobserve(element);
            this._followers.delete(element);
        };
    }

    /** Begins to take the changes from the browser, which only heeds the margin around the part that scrolls. */
    private Observe(scrollingPart: Element | null): IntersectionObserver {
        this._observer = new IntersectionObserver(entries => {
            entries.forEach(({ target: element, isIntersecting: isNear }) => {
                this._followers.get(element)?.(isNear);
            });
        }, { root: scrollingPart, rootMargin: _margin });
        return this._observer;
    }
}