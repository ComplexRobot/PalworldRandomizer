import type { CSSProperties } from "react";
import type { ILength } from "./ILength.ts";
import type { IPlace } from "./IPlace.ts";

/** The length in CSS. */
function CssLength(length: ILength): string {
    return `calc(${String(100 * length.Share)}% + ${String(length.Strips)} * var(--panel-strip-width))`;
}

/**
 * The style that puts an element at the place. An element that does not show keeps its size, so that what it holds
 * keeps its scroll position, but takes neither the pointer nor the focus.
 */
export function PlaceStyle(place: IPlace, isShown: boolean): CSSProperties {
    return {
        left: CssLength(place.Left),
        top: CssLength(place.Top),
        width: CssLength(place.Width),
        height: CssLength(place.Height),
        visibility: isShown ? "visible" : "hidden",
    };
}