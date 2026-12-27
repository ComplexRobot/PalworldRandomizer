import type { IAreaSize } from "./IAreaSize.ts";

/** The pixels of a rem, which grow with the text size of the browser. */
export function PixelsOfRem(): number {
    return Number.parseFloat(getComputedStyle(document.documentElement).fontSize);
}

/** The size in rem of the rectangle, whose sides are in pixels, or null for an empty one. */
export function SizeInRem(rectangle: DOMRectReadOnly): IAreaSize | null {
    const rem = PixelsOfRem();
    const isEmpty = rectangle.width === 0 && rectangle.height === 0;
    return isEmpty ? null : { Width: rectangle.width / rem, Height: rectangle.height / rem };
}

/** Hands the size in rem that the element has now to the function, or null while the element does not show. */
export function ReadSize(element: Element, take: (size: IAreaSize | null) => void): void {
    take(SizeInRem(element.getBoundingClientRect()));
}