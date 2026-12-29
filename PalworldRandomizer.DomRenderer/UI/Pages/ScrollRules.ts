import { Distance, type IPoint } from "../Shared/IPoint.ts";
import type { IScrolledSize } from "./IScrolledSize.ts";
import type { IScrollPlace } from "./IScrollPlace.ts";

/** How far two positions may differ and count as one, because a browser rounds some of the lengths, in CSS pixels. */
const _rounding = 1;

/** The position nearest to the wanted one that an element of the size can show. */
function NearestTo(wanted: IPoint, size: IScrolledSize): IPoint {
    return {
        Left: Math.min(wanted.Left, size.ContentWidth - size.Width),
        Top: Math.min(wanted.Top, size.ContentHeight - size.Height),
    };
}

/** Whether an element of the size can show the position, give or take what a browser rounds. */
function CanShow(position: IPoint, size: IScrolledSize): boolean {
    return Distance(position, NearestTo(position, size)) <= _rounding;
}

/** Whether the element has the size at which the user left it. */
function HasFormerSize(place: IScrollPlace, size: IScrolledSize): boolean {
    return size.Width === place.Width && size.Height === place.Height;
}

/**
 * Whether the browser and not the user scrolled the element to the position: the one of the last look, or the nearest
 * to the wanted one at another size. At the former size, a nearer position comes from shorter content.
 */
function IsByBrowser(place: IScrollPlace, size: IScrolledSize, now: IPoint): boolean {
    return Distance(now, place.Shown) === 0
        || (!HasFormerSize(place, size) && Distance(now, NearestTo(place.Wanted, size)) <= _rounding);
}

/**
 * The place of an element of the size that is at the position now. The position is the one that the user wants, unless
 * the element has a former place and the browser moved it from there. An element that lost its size is hidden. No
 * browser tells its position then, and it keeps its former place.
 */
export function PlaceAt(now: IPoint, size: IScrolledSize, former?: IScrollPlace): IScrollPlace {
    if (former !== undefined && former.Height > 0 && size.Height === 0) {
        return former;
    }

    return former !== undefined && IsByBrowser(former, size, now) ? { ...former, Shown: now }
        : { Wanted: now, Width: size.Width, Height: size.Height, Shown: now, IsLimited: false };
}

/**
 * The place of an element of the size whose content opened again. The element went to the position now, the nearest to
 * the one that the user wants there.
 */
export function ReopenedPlace(former: IScrollPlace, size: IScrolledSize, now: IPoint): IScrollPlace {
    return { ...former, Shown: now, IsLimited: !CanShow(former.Wanted, size) };
}

/**
 * The place of an element that changed to the size and is at the position now, with the position that it has to show.
 * That is the wanted one when the element has its former size, or is or was too large for that position. At another
 * size it is the present one, because the browser can keep the same lines in view while their text wraps anew.
 */
export function FittedPlace(place: IScrollPlace, size: IScrolledSize, now: IPoint): IScrollPlace {
    const isLimited = !CanShow(place.Wanted, size);
    const goesBack = isLimited || place.IsLimited || HasFormerSize(place, size);
    return { ...place, Shown: goesBack ? place.Wanted : now, IsLimited: isLimited };
}