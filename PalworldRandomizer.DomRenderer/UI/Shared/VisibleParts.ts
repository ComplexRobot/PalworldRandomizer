/** Tells of each element that it follows whether a part of it shows, also in a part of the page that scrolls. */
export class VisibleParts {
    /** The function that takes the changes of each element. */
    private readonly _followers = new Map<Element, (isVisible: boolean) => void>();

    /** What the browser tells the changes, from the first element on. */
    private _observer: IntersectionObserver | null = null;

    /** Calls the function soon and after each change, until the returned call. */
    public Follow(element: Element, changed: (isVisible: boolean) => void): () => void {
        const observer = this._observer ?? this.Observe();
        this._followers.set(element, changed);
        observer.observe(element);
        return () => {
            observer.unobserve(element);
            this._followers.delete(element);
        };
    }

    /** Begins to take the changes from the browser. */
    private Observe(): IntersectionObserver {
        this._observer = new IntersectionObserver(entries => {
            entries.forEach(({ target: element, isIntersecting: isVisible }) => {
                this._followers.get(element)?.(isVisible);
            });
        });
        return this._observer;
    }
}