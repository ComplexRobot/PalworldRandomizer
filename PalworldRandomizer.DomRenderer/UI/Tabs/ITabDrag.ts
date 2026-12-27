import type { Area } from "../Shared/Area.ts";
import type { IPoint } from "../Shared/IPoint.ts";
import type { IDragAreas } from "./IDragAreas.ts";
import type { ITabShift } from "./ITabShift.ts";

/** The drag of a tab, which the strip tells what the pointer does and which tells the strip where the tab shows. */
export interface ITabDrag {
    /** Whether the pointer drags a tab. */
    readonly IsDragging: boolean;

    /**
     * Takes a press of the left button at the point on the tab of the number, which takes the area. The next move makes
     * it a drag.
     */
    Press(id: number, point: IPoint, area: Area): void;

    /** Takes the point to which the pointer of the pressed tab moved, or where it came up. */
    Move(point: IPoint): void;

    /** Ends the drag and leaves the tab in its place in the strip, so that no later move moves it. */
    End(): void;

    /** Ends the drag and puts the tab back to its place before it. */
    Cancel(): void;

    /** Ends the drag as a release of the pointer does, which drops the tab on the pages when it is over them. */
    Drop(): void;

    /**
     * Moves the dragged tab to the place that fits the pointer. Returns its place before and how far it lies from it,
     * or null when it lies in its place: without a drag, which closing the tab ends, and while the pointer is not over
     * the strip. Measure gives the areas during a drag.
     */
    Follow(measure: () => IDragAreas): ITabShift | null;
}