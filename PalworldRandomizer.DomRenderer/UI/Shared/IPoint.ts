/** A point in the window, in pixels from its top left corner. */
export interface IPoint {
    /** The distance from the left side of the window. */
    readonly Left: number;

    /** The distance from the top of the window. */
    readonly Top: number;
}

/** The point of the mouse or pointer event in the window. */
export function PointOf(event: Pick<MouseEvent, "clientX" | "clientY">): IPoint {
    return { Left: event.clientX, Top: event.clientY };
}

/** The larger of the distances between the points across and down. */
export function Distance(first: IPoint, second: IPoint): number {
    return Math.max(Math.abs(first.Left - second.Left), Math.abs(first.Top - second.Top));
}