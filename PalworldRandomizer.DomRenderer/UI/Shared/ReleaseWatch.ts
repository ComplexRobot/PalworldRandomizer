import { IsLeftDown, LeftButton } from "./MouseButtons.ts";

/**
 * What an event of a pointer tells of the left button since its press: it is still down, it came up with the event, its
 * release was lost, or its release was lost or is still to come.
 */
type ButtonState = "Down" | "Released" | "Lost" | "Unclear";

/** The milliseconds from the first move without the button to a move that can no longer come before the release. */
const _longestWait = 100;

/**
 * Tells a release of the left button that the page missed from one that is still to come. WebKit on a Mac fills in the
 * buttons of a move when it handles the move. So the last moves before a release can already say that no button is
 * down, and the release comes right after them. After a release that the page missed, such moves go on, or the button
 * goes down again.
 */
export class ReleaseWatch {
    /** When the first move without the button since the last event with it happened, or null before such a move. */
    private _upSince: number | null = null;

    /** Takes each next event of the pointer, but not its cancel, and returns what it tells of the button. */
    public Take(event: Pick<PointerEvent, "type" | "button" | "buttons" | "timeStamp">): ButtonState {
        if (event.type === "pointerdown" || IsLeftDown(event)) {
            const isNewPress = event.type === "pointerdown" || this._upSince !== null;
            this._upSince = null;
            return isNewPress ? "Lost" : "Down";
        }

        if (event.button === LeftButton) {
            return "Released";
        }

        this._upSince ??= event.timeStamp;
        return event.timeStamp - this._upSince > _longestWait ? "Lost" : "Unclear";
    }
}