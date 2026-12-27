import { type ReactNode, useState } from "react";
import type { Arrangement } from "./Arrangement.ts";
import type { ArrangementChange } from "./ArrangementChange.ts";
import { BorderControl } from "./BorderControl.ts";
import { BorderPosition } from "./BorderSizes.ts";
import type { IAreaMeasures } from "./IAreaMeasures.ts";
import type { IBorder } from "./IBorder.ts";
import { PlaceStyle } from "./PlaceStyle.ts";

/** What a border shows and does. */
interface IDockedBorderProperties {
    /** The arrangement that takes the changes. */
    readonly Arrangement: Arrangement;

    /** The arrangement with the sizes that the user sees. */
    readonly Shown: Arrangement;

    /** The border. */
    readonly Border: IBorder;

    /** The names of the parts before the border as the user reads them. */
    readonly Name: string;

    /** The measures of the area of the arrangement in the direction of the border. */
    readonly Measures: IAreaMeasures;

    /** Makes the change to the arrangement. */
    readonly OnChange: (change: ArrangementChange) => void;
}

/**
 * A border that the user drags or moves with the arrow keys, as the window splitter pattern of the ARIA Authoring
 * Practices Guide describes it. It goes by the parts before it, and its value is their percentage of the length that
 * they share with the parts after it.
 */
export function DockedBorder(properties: IDockedBorderProperties): ReactNode {
    const { Shown: shown, Border: border } = properties;
    const [isDragged, setIsDragged] = useState(false);
    const control = BorderControl({
        Arrangement: properties.Arrangement, Shown: shown, Border: border, Measures: properties.Measures,
        OnChange: properties.OnChange, OnDrag: setIsDragged,
    });
    return <div role="separator" className="docked-border" aria-label={properties.Name}
        aria-orientation={border.Direction === "Row" ? "vertical" : "horizontal"} aria-valuemin={0} aria-valuemax={100}
        aria-valuenow={BorderPosition(shown, border)} data-dragged={isDragged}
        style={PlaceStyle(border.Place, true)} {...control} />;
}