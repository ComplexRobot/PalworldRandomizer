/** The state of the contents of a name that the tests brought into the page. */
export interface IContentsState {
    /** Whether the text box shows, which it does not while its page or its part of the page is hidden. */
    readonly Shown: boolean;

    /** The text in the text box. */
    readonly Text: string;

    /** The part of that text that is selected. */
    readonly Selected: string;

    /** The pixels by which the box around the text box is scrolled to the right. */
    readonly Right: number;

    /** The pixels by which that box is scrolled down. */
    readonly Down: number;

    /** The label of the element of the page with the focus, or the name of its tag when it has no label. */
    readonly Focused: string;
}