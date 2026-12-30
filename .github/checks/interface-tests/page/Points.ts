import type { IPoint } from "../../../../PalworldRandomizer.DomRenderer/UI/Shared/IPoint.ts";

/** The middle of the first element that the selector finds. */
export function MiddleOf(selector: string): IPoint {
    const element = document.querySelector(selector);

    if (element === null) {
        throw new Error(`The page has no ${selector}`);
    }

    return Middle(element);
}

/** The middle of the element. */
export function Middle(element: Element): IPoint {
    const { left, top, width, height } = element.getBoundingClientRect();
    return { Left: Math.floor(left + width / 2), Top: Math.floor(top + height / 2) };
}