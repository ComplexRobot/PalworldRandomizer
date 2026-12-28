import { IsByPointer, IsLaterClick } from "../../Renderer/PointerClicks.ts";
import { Distance, PointOf } from "./IPoint.ts";
import { WatchWindow } from "./WatchWindow.ts";

/** The type of the pointer that is a mouse. */
const _mouse = "mouse";

/** The longest time from one tap to the next one of a double tap, in milliseconds. */
const _tapTime = 500;

/** How far the taps of a double tap lie apart at most, across or down, in pixels. */
const _tapReach = 20;

/** Where and when a pointer clicked or pressed. */
type Press = Pick<MouseEvent, "clientX" | "clientY" | "timeStamp">;

/** Whether a tap at the second press belongs to a double tap that began with the first one. */
function IsDoubleTap(first: Press, second: Press): boolean {
    return second.timeStamp - first.timeStamp <= _tapTime && Distance(PointOf(first), PointOf(second)) <= _tapReach;
}

/**
 * Drops the second click of a double-click or a double tap that starts with the click, and each further one. A button
 * calls it at a click that puts something else under the pointer, on which the second click would act. The next press
 * that is a first click ends it. The browser counts the clicks of a mouse by the settings of the system. It does not
 * count taps on every system: Safari on an iPhone counts a second tap only where the page listens for double-clicks. So
 * the time and the distance between two taps decide.
 */
export function DropSecondClick(first: MouseEvent): void {
    let last: Press = first;
    let isTap = false;
    let isSecond = false;

    /** Drops the event when it belongs to a second click, and ends the watch otherwise. */
    function Decide(event: MouseEvent): void {
        if (isSecond) {
            event.preventDefault();
            event.stopPropagation();
        } else {
            endPointers();
            endClicks();
        }
    }

    /** Takes the press of a pointer. That of a mouse counts no clicks, so the next event of the mouse decides. */
    function TakePointer(event: PointerEvent): void {
        isTap = event.pointerType !== _mouse;

        if (isTap) {
            isSecond = IsDoubleTap(last, event);
            last = event;
            Decide(event);
        }
    }

    /** Takes a press or a click of the mouse, or one that the browser makes of a tap. Leaves alone a click by a key. */
    function TakeClick(event: MouseEvent): void {
        if (IsByPointer(event)) {
            isSecond = isTap ? isSecond : IsLaterClick(event);
            Decide(event);
        }
    }

    if (!IsByPointer(first)) {
        return;
    }

    const endPointers = WatchWindow(["pointerdown"], TakePointer);
    const endClicks = WatchWindow(["mousedown", "click"], TakeClick);
}