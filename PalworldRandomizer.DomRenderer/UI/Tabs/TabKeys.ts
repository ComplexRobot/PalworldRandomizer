import { PlaceAfter } from "../Shared/PlaceAfter.ts";

/** The key that closes the tab with the focus. */
export const CloseKey = "Delete";

/**
 * The place of the tab to which the key moves the focus from the tab at the place, or null when the key moves no focus.
 * Left and Right go round the ends, as in the tabs pattern of the WAI-ARIA Authoring Practices.
 */
export function FocusedPlace(key: string, place: number, count: number): number | null {
    switch (key) {
        case "ArrowLeft":
            return PlaceAfter(place, -1, count);
        case "ArrowRight":
            return PlaceAfter(place, 1, count);
        case "Home":
            return 0;
        case "End":
            return count - 1;
        default:
            return null;
    }
}