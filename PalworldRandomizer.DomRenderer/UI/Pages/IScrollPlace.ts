import type { IPoint } from "../Shared/IPoint.ts";

/** Where the user left an element that scrolls. The positions tell how far it is scrolled, in CSS pixels. */
export interface IScrollPlace {
    /** The position to which the user scrolled the element. */
    readonly Wanted: IPoint;

    /** The width in which the element showed its content then, in CSS pixels. */
    readonly Width: number;

    /** The height in which it did. */
    readonly Height: number;

    /** The position of the element when ScrollPlaces last looked. A later event can still tell this position. */
    readonly Shown: IPoint;

    /**
     * Whether the element was too large for the wanted position when it last changed its size or its content opened
     * again.
     */
    readonly IsLimited: boolean;
}