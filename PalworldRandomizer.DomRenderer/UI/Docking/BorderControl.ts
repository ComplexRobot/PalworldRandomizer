import type { HTMLAttributes } from "react";
import type { IPoint } from "../Shared/IPoint.ts";
import type { IPointerDrag } from "../Shared/IPointerDrag.ts";
import { PointerDragHandlers } from "../Shared/PointerDrag.ts";
import { HasModifier } from "../Shortcuts/KeyPress.ts";
import type { ArrangementChange } from "./ArrangementChange.ts";
import { BorderMove, BorderReturn } from "./BorderSizes.ts";
import { Axes, type Direction } from "./Direction.ts";
import type { IBorder } from "./IBorder.ts";
import type { IBorderControl } from "./IBorderControl.ts";
import { PixelsOfRem } from "./Rem.ts";

/** The attributes with which the element of a border takes the focus and the input of the user. */
type BorderAttributes = Pick<HTMLAttributes<HTMLElement>, "tabIndex" | "onKeyDown" | "onPointerDown" | "onPointerMove">;

/** How far a press of an arrow key moves a border, in rem. */
const _keyStep = 1;

/** The keys that move each border as far as it goes, with their distances. */
const _endDistances: readonly (readonly [string, number])[] = [["Home", -Infinity], ["End", Infinity]];

/**
 * How far each key moves a border between neighbors in a row or in a column, to the right or down, in rem. The names of
 * the keys are also those of the number pad while Num Lock is off.
 */
const _keyDistances: Readonly<Record<Direction, ReadonlyMap<string, number>>> = {
    Row: new Map([["ArrowLeft", -_keyStep], ["ArrowRight", _keyStep], ..._endDistances]),
    Column: new Map([["ArrowUp", -_keyStep], ["ArrowDown", _keyStep], ..._endDistances]),
};

/** The place of the point in the direction in which the neighbors of the border follow each other. */
function PlaceOf(point: IPoint, border: IBorder): number {
    return point[Axes[border.Direction].Start];
}

/** The change that moves the border by the distance in rem from where it was when the user took hold of it. */
function MoveBy(control: IBorderControl, distance: number): ArrangementChange {
    return BorderMove(control.Arrangement, control.Shown, control.Border, control.Measures, distance);
}

/** Whether the change moves the border from where it was when the user took hold of it. */
function IsMove(control: IBorderControl, change: ArrangementChange): boolean {
    return change(control.Arrangement) !== control.Arrangement;
}

/**
 * The drag that a press on the border at the point may become. Escape brings the former sizes back, and any other end
 * keeps the new ones.
 */
function BorderDrag(control: IBorderControl, start: IPoint): IPointerDrag {
    const { Arrangement: arrangement, Border: border, OnChange: onChange, OnDrag: onDrag } = control;
    const rem = PixelsOfRem();
    const goBack = BorderReturn(arrangement, border);
    let last = goBack;
    return {
        Reach: 0,

        /** Moves the border as far as the pointer moved. */
        Move(point) {
            onDrag(true);
            last = MoveBy(control, (PlaceOf(point, border) - PlaceOf(start, border)) / rem);
            onChange(last, true);
        },

        /**
         * Brings the former sizes back after Escape, and keeps the present ones otherwise. The parts can be others by
         * now, so the last move is not made again.
         */
        End(ending) {
            onDrag(false);

            if (ending === "Escaped") {
                onChange(goBack, true);
            } else if (IsMove(control, last)) {
                onChange(present => present);
            }
        },
    };
}

/**
 * The attributes with which the element of a border takes the focus, the arrow keys and the drag of a pointer. A border
 * that is where it was in the end changes nothing for good.
 */
export function BorderControl(control: IBorderControl): BorderAttributes {
    return {
        tabIndex: 0,
        ...PointerDragHandlers(start => BorderDrag(control, start)),

        /** Moves the border by the key, and cancels what the browser does with it. */
        onKeyDown(event) {
            const distances = _keyDistances[control.Border.Direction];
            const distance = HasModifier(event) ? undefined : distances.get(event.key);

            if (distance === undefined) {
                return;
            }

            event.preventDefault();
            const change = MoveBy(control, distance);

            if (IsMove(control, change)) {
                control.OnChange(change);
            }
        },
    };
}