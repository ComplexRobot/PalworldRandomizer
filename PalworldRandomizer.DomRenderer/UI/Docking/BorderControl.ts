import type { HTMLAttributes } from "react";
import type { IPoint } from "../Shared/IPoint.ts";
import { PointerDragHandlers } from "../Shared/PointerDrag.ts";
import { ChordOf } from "../Shortcuts/KeyPress.ts";
import type { Arrangement } from "./Arrangement.ts";
import type { ArrangementChange } from "./ArrangementChange.ts";
import { BorderMove, BorderReturn } from "./BorderSizes.ts";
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
    readonly OnChange: (change: ArrangementChange) => void;

    /** Takes whether a pointer drags the border. */
    readonly OnDrag: (isDragged: boolean) => void;
}

/** The attributes with which the element of a border takes the focus and the input of the user. */
type BorderAttributes = Pick<HTMLAttributes<HTMLElement>, "tabIndex" | "onKeyDown" | "onPointerDown" | "onPointerMove">;

/** How far a press of an arrow key moves a border, in rem. */
const _keyStep = 1;

/**
 * How far each key moves a border between neighbors in a row or in a column, to the right or down, in rem. Home and
 * End move it as far as it goes.
 */
const _keyDistances: Readonly<Record<IBorder["Direction"], ReadonlyMap<string, number>>> = {
    Row: new Map([["ArrowLeft", -_keyStep], ["ArrowRight", _keyStep], ["Home", -Infinity], ["End", Infinity]]),
    Column: new Map([["ArrowUp", -_keyStep], ["ArrowDown", _keyStep], ["Home", -Infinity], ["End", Infinity]]),
};

/** The place of the point in the direction in which the neighbors of the border follow each other. */
function PlaceOf(point: IPoint, border: IBorder): number {
    return border.Direction === "Row" ? point.Left : point.Top;
}

/**
 * The attributes with which the element of a border takes the focus, the arrow keys and the drag of a pointer. A drag
 * that ends with Escape brings the former sizes back, and any other end keeps the new ones.
 */
export function BorderControl(control: IBorderControl): BorderAttributes {
    const { Arrangement: arrangement, Border: border, OnChange: onChange, OnDrag: onDrag } = control;

    /** Moves the border by the distance in rem from where it was when the user took hold of it. */
    function MoveBy(distance: number): void {
        onChange(BorderMove(arrangement, control.Shown, border, control.Measures, distance));
    }

    return {
        tabIndex: 0,
        ...PointerDragHandlers(start => {
            const rem = PixelsOfRem();
            return {
                Reach: 0,

                /** Moves the border as far as the pointer moved. */
                Move(point) {
                    onDrag(true);
                    MoveBy((PlaceOf(point, border) - PlaceOf(start, border)) / rem);
                },

                /** Brings the former sizes back after Escape. */
                End(ending) {
                    onDrag(false);

                    if (ending === "Escaped") {
                        onChange(BorderReturn(arrangement, border));
                    }
                },
            };
        }),

        /** Moves the border by the key, and cancels what the browser does with it. */
        onKeyDown(event) {
            const distance = _keyDistances[border.Direction].get(ChordOf(event));

            if (distance !== undefined) {
                event.preventDefault();
                MoveBy(distance);
            }
        },
    };
}