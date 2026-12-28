import { type PointerEventHandler, useLayoutEffect, useRef, useState } from "react";
import { flushSync } from "react-dom";
import type { INumberControl } from "./INumberControl.ts";
import type { INumberRange } from "./INumberRange.ts";
import type { IPoint } from "./IPoint.ts";
import type { IPointerDrag } from "./IPointerDrag.ts";
import { NumberDrag } from "./NumberDrag.ts";
import { TellNumberDrag } from "./NumberEvents.ts";
import { DragPressHandler } from "./PointerDrag.ts";
import { WatchButtonUp } from "./WatchButtonUp.ts";

/** What the box has as of its last drawing. */
interface IDrawnNumber {
    /** The number that shows, or that the typed text gives. */
    readonly Number: number;

    /** The numbers that the user can choose from. */
    readonly Range: INumberRange;

    /** Takes a new number. */
    readonly Take: (number: number) => void;
}

/** The drag of a number. */
interface INumberDragState {
    /** The number of the drag so far, or null without a drag. */
    readonly Number: number | null;

    /** Whether the button is still down after Escape ended a drag. */
    readonly IsHeld: boolean;

    /** Takes a press that may become a drag. */
    readonly TakePress: PointerEventHandler<HTMLElement>;
}

/**
 * The drag of the number. When it starts, an unfinished entry in another box counts first, which can change the number
 * and its limits. So the drag starts from what the box has after that, and at its end the newest function takes the
 * number. The element around the box captures the pointer. A browser first gives a finger to an element inside a text
 * box, and the box itself would seem to lose the finger when it captures it.
 */
export function useNumberDrag(number: number, control: INumberControl,
    take: (number: number) => void): INumberDragState {
    const [dragged, setDragged] = useState<number | null>(null);
    const [isHeld, setIsHeld] = useState(false);
    const drawing: IDrawnNumber = { Number: number, Range: control, Take: take };
    const drawn = useRef(drawing);
    useLayoutEffect(() => {
        drawn.current = drawing;
    });
    useLayoutEffect(() => isHeld ? WatchButtonUp(() => {
        setIsHeld(false);
    }) : undefined, [isHeld]);

    /** The drag of the number in the box that a press at the point may become. */
    function DragFrom(press: IPoint, box: HTMLElement): IPointerDrag {
        const drag = NumberDrag(press, () => {
            flushSync(() => {
                TellNumberDrag(box);
            });
            return drawn.current;
        }, setDragged, last => {
            drawn.current.Take(last);
        });
        return {
            ...drag,
            Captor: box.parentElement ?? box,

            /** Ends the drag, and notes whether its button is still down. */
            End(ending) {
                drag.End(ending);
                setIsHeld(ending === "Escaped");
            },
        };
    }

    return {
        Number: dragged,
        IsHeld: isHeld,

        /** Lets the press become a drag, unless the box is disabled. */
        TakePress(event) {
            const box = event.currentTarget;

            if (control.disabled !== true) {
                DragPressHandler(press => DragFrom(press, box))(event);
            }
        },
    };
}