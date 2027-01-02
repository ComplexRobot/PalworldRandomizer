import type { IPoint } from "../../../../PalworldRandomizer.DomRenderer/UI/Shared/IPoint.ts";

/** The middle of the element. */
export function Middle(element: Element): IPoint {
    const { left, top, width, height } = element.getBoundingClientRect();
    return { Left: Math.floor(left + width / 2), Top: Math.floor(top + height / 2) };
}