import type { HTMLAttributes } from "react";
import type { IPoint } from "../Shared/IPoint.ts";
import { PointerDragHandlers } from "../Shared/PointerDrag.ts";
import { HasModifier } from "../Shortcuts/KeyPress.ts";
import type { Arrangement } from "./Arrangement.ts";
import type { ArrangementChange } from "./ArrangementChange.ts";
import { BorderMove, BorderReturn } from "./BorderSizes.ts";
import type { ChangeHandler } from "./ChangeHandler.ts";
import type { IAreaMeasures } from "./IAreaMeasures.ts";
import type { IBorder } from "./IBorder.ts";
import { PixelsOfRem } from "./Rem.ts";

/** What the user moves a border with, and what follows. */
interface IBorderControl {
    /** The arrangement that takes the changes. */
    readonly Arrangement: Arrangement;

    /** The arrangement with the sizes that the user sees. */
    readonly Shown: Arrangement;

    /** The border. */
    readonly Border: IBorder;

    /** The measures of the area of the arrangement in the direction of the border. */
    readonly Measures: IAreaMeasures;

    /** Makes the change to the arrangement. */
    readonly OnChange: ChangeHandler;

    /** Takes whether a pointer drags the border. */
    readonly OnDrag: (isDragged: boolean) => void;
}

/** The attributes with which the element of a border takes the focus and the input of the user. */
type BorderAttributes = Pick<HTMLAttributes<HTMLElement>, "tabIndex" | "onKeyDown" | "onPointerDown" | "onPointerMove">;

/** How far a press of an arrow key moves a border, in rem. */
const _keyStep = 1;

/**
 * How far each key moves a border between neighbors in a row or in a column, to the right or down, in rem. Home and
 * End move it as far as it goes. The names of the keys are also those of the number pad while Num Lock is off.
 */
const _keyDistances: Readonly<Record<IBorder["Direction"], ReadonlyMap<string, number>>> = {
    Row: new Map([["ArrowLeft", -_keyStep], ["ArrowRight", _keyStep], ["Home", -Infinity], ["End", Infinity]]),
    Column: new Map([["ArrowUp", -_keyStep], ["ArrowDown", _keyStep], ["Home", -Infinity], ["End", Infinity]]),
};

/** The place of the point in the direction in which the neighbors of the border follow each other. */
function PlaceOf(point: IPoint, border: IBorder): number {
    return border.Direction === "Row" ? point.Left : point.Top;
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
 * The attributes with which the element of a border takes the focus, the arrow keys and the drag of a pointer. A drag
 * that ends with Escape brings the former sizes back, and any other end keeps the new ones. A border that is where it
 * was in the end changes nothing for good.
 */
export function BorderControl(control: IBorderControl): BorderAttributes {
    const { Arrangement: arrangement, Border: border, OnChange: onChange, OnDrag: onDrag } = control;

    return {
        tabIndex: 0,
        ...PointerDragHandlers(start => {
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
                 * Brings the former sizes back after Escape, and keeps the present ones otherwise. The parts can be
                 * others by now, so the last move is not made again.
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
        }),

        /** Moves the border by the key, and cancels what the browser does with it. */
        onKeyDown(event) {
            const distance = HasModifier(event) ? undefined : _keyDistances[border.Direction].get(event.key);

            if (distance === undefined) {
                return;
            }

            event.preventDefault();
            const change = MoveBy(control, distance);

            if (IsMove(control, change)) {
                onChange(change);
            }
        },
    };
}