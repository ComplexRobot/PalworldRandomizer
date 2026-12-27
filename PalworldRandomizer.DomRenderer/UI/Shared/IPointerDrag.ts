import type { DragEnding } from "./DragEnding.ts";
import type { IPoint } from "./IPoint.ts";

/** A drag that a press of the pointer may become. */
export interface IPointerDrag {
    /** How far the pointer goes, across or down, while the press is still a click. Further away, the drag starts. */
    readonly Reach: number;

    /** The element that captures the pointer during the drag, or the pressed one without this member. */
    readonly Captor?: Element;

    /** Whether the wheel scrolls the page during the drag. Without this member it does not. */
    readonly ScrollsByWheel?: boolean;

    /** Takes each new point of the pointer in the window during the drag, the first one when the drag starts. */
    readonly Move: (point: IPoint) => void;

    /** Takes the end of the drag, once for each drag that started. */
    readonly End: (ending: DragEnding) => void;
}