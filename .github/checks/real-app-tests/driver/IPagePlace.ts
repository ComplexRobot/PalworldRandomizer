/** Where the page lies on the screen, in the pixels of the screen. */
export interface IPagePlace {
    /** The distance of the page from the left side of the screen. */
    readonly Left: number;

    /** The distance from the top. */
    readonly Top: number;

    /** The width. */
    readonly Width: number;

    /** The height. */
    readonly Height: number;
}