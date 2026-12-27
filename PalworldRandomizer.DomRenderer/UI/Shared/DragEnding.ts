/**
 * How a drag ended: with the release of the pointer, with the key Escape, because the browser took the pointer over, as
 * for a finger that scrolls, or because the page lost the pointer or the window lost the focus.
 */
export type DragEnding = "Released" | "Escaped" | "Canceled" | "Lost";