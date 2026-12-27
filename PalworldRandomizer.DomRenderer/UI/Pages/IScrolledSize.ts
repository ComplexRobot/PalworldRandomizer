/** The size of an element that scrolls and that of its content, in CSS pixels. */
export interface IScrolledSize {
    /** The width in which the element shows its content. */
    readonly Width: number;

    /** The height in which it does. */
    readonly Height: number;

    /** The width of the content. */
    readonly ContentWidth: number;

    /** The height of the content. */
    readonly ContentHeight: number;
}