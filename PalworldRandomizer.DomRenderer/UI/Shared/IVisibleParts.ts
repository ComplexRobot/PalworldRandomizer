/** Tells of each element that it follows, all in one part of the page that scrolls, whether it is near what shows. */
export interface IVisibleParts {
    /** Calls the function soon and after each change, until the returned call. */
    Follow(element: Element, changed: (isNear: boolean) => void): () => void;
}