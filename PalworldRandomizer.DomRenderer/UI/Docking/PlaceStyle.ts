import type { CSSProperties } from "react";
import { StripSize } from "./AreaMeasures.ts";
import type { ILength } from "./ILength.ts";
import type { IPlace } from "./IPlace.ts";

/** The length in CSS. */
function CssLength(length: ILength): string {
    const border = length.EndsAtBorder === true ? " - var(--docked-border-width)" : "";
    return `calc(${String(100 * length.Share)}% + ${String(length.Strips * StripSize)}rem${border})`;
}

/**
 * The style that puts an element at the place in the element around it, which needs a position. An element that does
 * not show keeps its size, so that what it holds keeps its scroll position, but takes neither the pointer nor the
 * focus.
 */
export function PlaceStyle(place: IPlace, isShown: boolean): CSSProperties {
    return {
        position: "absolute",
        left: CssLength(place.Left),
        top: CssLength(place.Top),
        width: CssLength(place.Width),
        height: CssLength(place.Height),
        visibility: isShown ? "visible" : "hidden",
    };
}