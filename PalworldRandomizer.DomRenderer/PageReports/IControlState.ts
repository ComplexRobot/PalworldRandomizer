/**
 * The state of the controls of a name that the page of the app shows. Without exactly one, every member about a single
 * control is empty, false or 0.
 */
export interface IControlState {
    /** How many controls of the name show. */
    readonly Count: number;

    /** The text in a text box, the choice in a dropdown, On or Off for a switch or an option, or empty for a button. */
    readonly Value: string;

    /** The text that is selected in the page or in its text box with the focus. */
    readonly Selected: string;

    /** Whether the control is disabled. */
    readonly Disabled: boolean;

    /** Whether the control has the focus. */
    readonly Focused: boolean;

    /** Whether the whole control shows, so that a click lands on it. */
    readonly Reachable: boolean;

    /** The distance of its left edge from that of the window of the page, in CSS pixels as each length here. */
    readonly Left: number;

    /** The distance of its upper edge from that of the window. */
    readonly Top: number;

    /** Its width. */
    readonly Width: number;

    /** Its height. */
    readonly Height: number;

    /** The width of the window. */
    readonly PageWidth: number;
}