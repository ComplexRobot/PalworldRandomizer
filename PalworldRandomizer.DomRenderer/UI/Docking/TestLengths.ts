import { StripSize } from "./AreaMeasures.ts";
import type { ILength } from "./ILength.ts";
import { TestRem } from "./TestRem.ts";

/** The length in an area of the size, in the unit in which the size and the width of a strip are given. */
export function LengthIn(length: ILength, size: number, stripWidth: number): number {
    return length.Share * size + length.Strips * stripWidth;
}

/** The pixels of the length in an area of the size in pixels, whose strips are as wide as in the app. */
export function PixelsOf(length: ILength, size: number): number {
    return LengthIn(length, size, StripSize * TestRem);
}