import type { Arrangement } from "./Arrangement.ts";
import type { ChangeHandler } from "./ChangeHandler.ts";
import type { IAreaMeasures } from "./IAreaMeasures.ts";
import type { IBorder } from "./IBorder.ts";

/** What the user moves a border with, and what follows. */
export interface IBorderControl {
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