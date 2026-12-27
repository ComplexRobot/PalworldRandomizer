import { type ReactNode, useState } from "react";
import { BorderControl } from "./BorderControl.ts";
import { BorderPosition } from "./BorderSizes.ts";
import type { IBorderControl } from "./IBorderControl.ts";
import { PlaceStyle } from "./PlaceStyle.ts";

/** What a border shows and does. */
interface IDockedBorderProperties extends Omit<IBorderControl, "OnDrag"> {
    /** The names of the parts before the border as the user reads them. */
    readonly Name: string;
}

/**
 * A border that the user drags or moves with the arrow keys, as the window splitter pattern of the ARIA Authoring
 * Practices Guide describes it. It goes by the parts before it, and its value is their percentage of the length that
 * they share with the parts after it.
 */
export function DockedBorder(properties: IDockedBorderProperties): ReactNode {
    const { Shown: shown, Border: border } = properties;
    const [isDragged, setIsDragged] = useState(false);
    const control = BorderControl({ ...properties, OnDrag: setIsDragged });
    return <div role="separator" className="docked-border" aria-label={properties.Name}
        aria-orientation={border.Direction === "Row" ? "vertical" : "horizontal"} aria-valuemin={0} aria-valuemax={100}
        aria-valuenow={BorderPosition(shown, border)} data-dragged={isDragged}
        style={PlaceStyle(border.Place, true)} {...control} />;
}