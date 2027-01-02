import type { IPoint } from "../../../../PalworldRandomizer.DomRenderer/UI/Shared/IPoint.ts";
import { Need } from "./Looks.ts";

/** The pixels by which two edges at the same place can differ, since an engine rounds them. */
const _tolerance = 1.5;

/** Whether the two places are the same. */
export function IsNear(first: number, second: number): boolean {
    return Math.abs(first - second) <= _tolerance;
}

/** Whether the two boxes share more than an edge, which an engine can round by a pixel. */
export function Overlap(first: DOMRect, second: DOMRect): boolean {
    return first.left < second.right - 1 && second.left < first.right - 1
        && first.top < second.bottom - 1 && second.top < first.bottom - 1;
}

/** Whether the inner box lies in the outer one. */
export function Contains(outer: DOMRect, inner: DOMRect): boolean {
    return inner.left >= outer.left - _tolerance && inner.right <= outer.right + _tolerance
        && inner.top >= outer.top - _tolerance && inner.bottom <= outer.bottom + _tolerance;
}

/** Whether the two boxes have the same place and size. */
export function IsSameBox(first: DOMRect, second: DOMRect): boolean {
    return Contains(first, second) && Contains(second, first);
}

/** The box of the window. */
export function WindowBox(): DOMRect {
    return new DOMRect(0, 0, innerWidth, innerHeight);
}

/** A look for whether the element that the selector finds lies in the window. */
export function LiesInWindow(selector: string): () => boolean {
    return () => Contains(WindowBox(), Need(selector).getBoundingClientRect());
}

/** Whether a user who points at the place hits the element. */
export function Hits(element: Element, { Left: left, Top: top }: IPoint): boolean {
    return element.contains(document.elementFromPoint(left, top));
}