import type { DOMAttributes, PointerEvent } from "react";
import { LeftButton } from "../Shared/PressHandlers.ts";
import type { TabDrag } from "./TabDrag.ts";

/** The bit in buttons of a pointer event that is set while the left button is down. */
const _leftButtonBit = 1;

/** The point of the pointer event in the window. */
function PointOf(event: PointerEvent) {
    return { Left: event.clientX, Top: event.clientY };
}

/** The handler of the tab of the number that hands the drag each press of the left button on the tab. */
export function TabPressHandler(drag: TabDrag, id: number): (event: PointerEvent) => void {
    return event => {
        if (event.button === LeftButton) {
            drag.Press(id, PointOf(event));
        }
    };
}

/**
 * The handlers of the element whose children are the entries of the strip, which hand the drag the moves of the pointer
 * and its end. The element, which stays in its place while the tabs move, captures the pointer of a drag, so that it
 * also gets the moves and the release outside the window. The drag ends when it loses the capture.
 */
export function StripDragHandlers(drag: TabDrag): Pick<DOMAttributes<HTMLElement>,
    "onPointerMove" | "onPointerUp" | "onPointerCancel" | "onLostPointerCapture"> {
    /** Ends the drag. */
    function End(): void {
        drag.End();
    }

    return {
        onPointerMove: event => {
            const strip = event.currentTarget;
            const isLeftButtonDown = (event.buttons & _leftButtonBit) !== 0;

            if (drag.Move(PointOf(event), isLeftButtonDown,
                () => Array.from(strip.children, entry => entry.getBoundingClientRect()))) {
                strip.setPointerCapture(event.pointerId);
            }
        },
        onPointerUp: End,
        onPointerCancel: End,
        onLostPointerCapture: event => {
            if (event.target === event.currentTarget) {
                End();
            }
        },
    };
}