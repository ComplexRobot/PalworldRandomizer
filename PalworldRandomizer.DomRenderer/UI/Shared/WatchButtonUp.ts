import { IsLeftDown } from "./MouseButtons.ts";
import { WatchWindow } from "./WatchWindow.ts";

/** The events of a pointer that can be the first ones without its button. */
const _pointerEvents = ["pointermove", "pointerup", "pointercancel"] as const;

/** Calls the function at each event of a pointer whose button is not down, until the returned call. */
export function WatchButtonUp(take: () => void): () => void {
    return WatchWindow(_pointerEvents, event => {
        if (!IsLeftDown(event)) {
            take();
        }
    });
}