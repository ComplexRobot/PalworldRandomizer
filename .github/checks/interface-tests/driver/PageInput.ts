/** One input of a user, in pixels of the page. */
export type PageInput = {
    /** The mouse or the pen moves, or presses or releases a button. */
    readonly Kind: "Move" | "Press" | "Release";

    /** The place across. */
    readonly Left: number;

    /** The place down. */
    readonly Top: number;

    /** The button that changes, or null for a move. */
    readonly Button: "left" | "middle" | "right" | "back" | "forward" | null;

    /** The buttons that are down afterward, as MouseEvent.buttons counts them. */
    readonly Held: number;

    /** How many clicks in a row this press or release belongs to. */
    readonly Clicks: number;

    /** The keys that are down, as the DevTools protocol counts them. */
    readonly Modifiers: number;

    /** Whether a pen does this. */
    readonly IsPen: boolean;
} | {
    /** The wheel turns. */
    readonly Kind: "Wheel";

    /** The place of the pointer across. */
    readonly Left: number;

    /** The place of the pointer down. */
    readonly Top: number;

    /** The pixels down. */
    readonly Down: number;
} | {
    /** A finger touches the screen for a moment. */
    readonly Kind: "Tap";

    /** The place across. */
    readonly Left: number;

    /** The place down. */
    readonly Top: number;

    /** Whether this is the second tap of a double tap. */
    readonly IsSecond: boolean;
} | {
    /** A finger comes down, moves or leaves. */
    readonly Kind: "FingerDown" | "FingerMove" | "FingerUp";

    /** The place across. */
    readonly Left: number;

    /** The place down. */
    readonly Top: number;
} | {
    /** A key goes down, again while it is held, or up. */
    readonly Kind: "KeyDown" | "KeyUp";

    /** The name of the key as Playwright knows it, such as KeyT. */
    readonly Key: string;
} | {
    /** An input method puts a text in at once. */
    readonly Kind: "Text";

    /** The text. */
    readonly Text: string;
};