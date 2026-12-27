import type { ILength } from "./ILength.ts";

/** The sum of the numbers. */
export function Total(numbers: readonly number[]): number {
    return numbers.reduce((sum, number) => sum + number, 0);
}

/** No length. */
export const NoLength: ILength = { Share: 0, Strips: 0 };

/** The sum of the two lengths. */
export function Sum(first: ILength, second: ILength): ILength {
    return { Share: first.Share + second.Share, Strips: first.Strips + second.Strips };
}

/** The length as many times as the factor says. */
export function Scaled(length: ILength, factor: number): ILength {
    return { Share: length.Share * factor, Strips: length.Strips * factor };
}

/** The first length less the second one. */
export function Difference(first: ILength, second: ILength): ILength {
    return Sum(first, Scaled(second, -1));
}