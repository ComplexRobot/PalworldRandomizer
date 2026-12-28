import { ClickReach } from "./ClickReach.ts";
import type { INumberRange } from "./INumberRange.ts";
import type { IPoint } from "./IPoint.ts";
import type { IPointerDrag } from "./IPointerDrag.ts";
import { NearestNumber } from "./NumberRules.ts";

/** What a drag starts from. */
interface INumberDragStart {
    /** The number. */
    readonly Number: number;

    /** The numbers that the drag can reach. */
    readonly Range: INumberRange;
}

/** A drag that goes on. */
interface IMovedNumber {
    /** What the drag started from. */
    readonly Start: INumberDragStart;

    /** The number that the pointer has reached. */
    readonly Last: number;
}

/**
 * How far the pointer goes, in pixels, before the number changes. It is twice the reach of any other click, because the
 * user could overlook that a click that slipped changed the number by one.
 */
const _reach = 2 * ClickReach;

/** How far the pointer goes for each further step, in pixels. */
const _stepWidth = 4;

/** The most steps of a drag, with which it gets from one end of every range to the other. */
const _mostSteps = 100;

/** How many steps of a drag through a large range have one size, and how many times larger the next ones are. */
const _sizeFactor = 10;

/**
 * The number that lies the count of steps above the start. The first ten steps have the size, and each further ten are
 * ten times larger than those before them. A larger step leads to the next multiple of its size, so that the user gets
 * round numbers.
 */
function StepsAbove(start: number, count: number, size: number): number {
    if (count <= _sizeFactor) {
        return start + count * size;
    }

    const nextSize = size * _sizeFactor;
    const end = start + _sizeFactor * size;
    return StepsAbove(Math.floor(end / nextSize) * nextSize, count - _sizeFactor, nextSize);
}

/**
 * The number to which a drag across by the distance changes the start, to the right for a greater number. In a small
 * range every step goes to the next number. The steps through a large one grow.
 */
function DraggedNumber(start: number, distance: number, range: INumberRange): number {
    const count = Math.min(Math.ceil((Math.abs(distance) - _reach) / _stepWidth), _mostSteps);

    if (count <= 0) {
        return start;
    }

    const direction = Math.sign(distance);
    const isSmall = range.Greatest - range.Least <= _mostSteps;
    const end = isSmall ? direction * start + count : StepsAbove(direction * start, count, 1);
    return NearestNumber(direction * end, range);
}

/**
 * The drag of the number that a press at the point may become. Begin gives what the drag starts from, once the pointer
 * has gone far enough and not at the press. OnDrag gets the number at each move, and null at the end. OnChange then
 * gets the last number, unless it is the one from the start. Escape takes the drag back, and so does a browser that
 * takes the pointer over, as for a finger that scrolls.
 */
export function NumberDrag(press: IPoint, begin: () => INumberDragStart, onDrag: (number: number | null) => void,
    onChange: (number: number) => void): IPointerDrag {
    let moved: IMovedNumber | null = null;
    return {
        Reach: _reach,

        /** Changes the number by the way of the pointer across. */
        Move(point) {
            const start = moved?.Start ?? begin();
            const last = DraggedNumber(start.Number, point.Left - press.Left, start.Range);
            moved = { Start: start, Last: last };
            onDrag(last);
        },

        /** Hands on the last number after a release and after a lost pointer. */
        End(ending) {
            onDrag(null);

            if (moved !== null && moved.Last !== moved.Start.Number && (ending === "Released" || ending === "Lost")) {
                onChange(moved.Last);
            }
        },
    };
}