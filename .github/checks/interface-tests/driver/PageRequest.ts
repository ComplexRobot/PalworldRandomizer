import type { PageInput } from "./PageInput.ts";

/** What the test in the page asks of the driver outside. */
export type PageRequest = {
    /** Send the inputs of one gesture, each without a wait for the one before. */
    readonly Kind: "Gesture";

    /** The inputs in their order. */
    readonly Inputs: readonly PageInput[];
} | {
    /** Give the window another size. */
    readonly Kind: "Size";

    /** The width in pixels. */
    readonly Width: number;

    /** The height in pixels. */
    readonly Height: number;
} | {
    /** Switch the contrast theme of the system on or off. */
    readonly Kind: "Contrast";

    /** Whether it is on afterward. */
    readonly IsOn: boolean;
} | {
    /** Set the text size in the settings of the browser, where the driver can. Settles with whether it did. */
    readonly Kind: "TextSize";

    /** The size in pixels. */
    readonly Size: number;
} | {
    /** Tell the roles and names of what the page shows, as a screen reader gets them. */
    readonly Kind: "Reader";
};