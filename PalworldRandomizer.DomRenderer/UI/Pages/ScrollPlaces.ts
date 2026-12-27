import { WatchNewContent } from "./PageEvents.ts";

/** How far an element is scrolled, or can be, in CSS pixels. */
interface IScroll {
    /** The distance to the right. */
    readonly Left: number;

    /** The distance down. */
    readonly Top: number;
}

/** Where the user left an element that scrolls. */
interface IScrollPlace {
    /** How far the user scrolled the element. */
    readonly Wanted: IScroll;

    /** The width in which the element showed its content then, in CSS pixels. */
    readonly Width: number;

    /** The height in which it did. */
    readonly Height: number;

    /** How far the element was scrolled when this class last looked. A later event can still tell this position. */
    readonly Shown: IScroll;

    /** Whether the element was too large for the wanted position when it last changed its size. */
    readonly IsLimited: boolean;
}

/** How far two positions may differ and count as one, because a browser rounds some of the lengths, in CSS pixels. */
const _rounding = 1;

/** How far the element is scrolled. */
function ScrollOf(box: Element): IScroll {
    return { Left: box.scrollLeft, Top: box.scrollTop };
}

/** The position nearest to the wanted one that the element can show at its size. */
function NearestTo(box: Element, wanted: IScroll): IScroll {
    return {
        Left: Math.min(wanted.Left, box.scrollWidth - box.clientWidth),
        Top: Math.min(wanted.Top, box.scrollHeight - box.clientHeight),
    };
}

/** Whether the positions differ by the distance at most, across and down. */
function AreNear(first: IScroll, second: IScroll, distance: number): boolean {
    return Math.abs(first.Left - second.Left) <= distance && Math.abs(first.Top - second.Top) <= distance;
}

/** Whether the element has the size at which the user left it. */
function HasFormerSize(box: Element, place: IScrollPlace): boolean {
    return box.clientWidth === place.Width && box.clientHeight === place.Height;
}

/**
 * Whether the browser and not the user scrolled the element to the position: the one of the last look, or the nearest
 * to the wanted one at another size. At the former size, a nearer position comes from shorter content.
 */
function IsByBrowser(box: Element, place: IScrollPlace, now: IScroll): boolean {
    return AreNear(now, place.Shown, 0)
        || (!HasFormerSize(box, place) && AreNear(now, NearestTo(box, place.Wanted), _rounding));
}

/** Scrolls the element to the position, or as near to it as it can. An element that is there already gets no call. */
function ScrollTo(box: Element, position: IScroll): void {
    if (!AreNear(ScrollOf(box), position, 0)) {
        box.scrollLeft = position.Left;
        box.scrollTop = position.Top;
    }
}

/**
 * The places to which the user scrolled a page and the elements in it. A browser moves the content of an element that
 * grows past the end of this content, and leaves it there when the element shrinks again. So an element that has its
 * former size again goes back to the place of the user, and meanwhile shows the nearest one. A new scroll by the user
 * and new content take the place of the former one.
 */
export class ScrollPlaces {
    /** The place of each element that the user scrolled, and of the page. */
    private readonly _places = new Map<Element, IScrollPlace>();

    /**
     * Brings the page, which came on the screen, and the elements in it back to their places, and notes their places
     * until the returned call.
     */
    public Keep(page: HTMLElement): () => void {
        const watch = new window.AbortController();
        const observer = new ResizeObserver(entries => {
            entries.forEach(entry => {
                this.Fit(entry.target);
            });
        });

        /** Notes where the element is scrolled, and watches the size of a new one. */
        const note = (box: Element): void => {
            if (!this._places.has(box)) {
                observer.observe(box);
            }

            this.Note(box);
        };
        this.ShowAgain(observer);
        note(page);
        page.addEventListener("scroll", event => {
            if (event.target instanceof Element) {
                note(event.target);
            }
        }, { capture: true, signal: watch.signal });
        const endNewContent = WatchNewContent(page, box => {
            this._places.delete(box);
            note(box);
        });
        return () => {
            Array.from(this._places.keys()).forEach(box => {
                this.Note(box);
            });
            endNewContent();
            observer.disconnect();
            watch.abort();
        };
    }

    /** Scrolls each known element to where it was when its page left the screen, and forgets those that are gone. */
    private ShowAgain(observer: ResizeObserver): void {
        this._places.forEach((place, box) => {
            if (box.isConnected) {
                ScrollTo(box, place.Shown);
                this.Fit(box);
                observer.observe(box);
            } else {
                this._places.delete(box);
            }
        });
    }

    /** Notes where the element is scrolled, as the place of the user unless the browser put it there. */
    private Note(box: Element): void {
        const place = this._places.get(box);
        const now = ScrollOf(box);

        if (place === undefined || !IsByBrowser(box, place, now)) {
            this._places.set(box,
                { Wanted: now, Width: box.clientWidth, Height: box.clientHeight, Shown: now, IsLimited: false });
        } else {
            this._places.set(box, { ...place, Shown: now });
        }
    }

    /**
     * Scrolls the element, whose size changed, to the wanted position when it has its former size, or is or was too
     * large for that position. At another size it leaves the element to the browser, which can keep the same lines in
     * view while their text wraps anew. An element without a size shows nothing and keeps its place.
     */
    private Fit(box: Element): void {
        const place = this._places.get(box);

        if (place === undefined || box.clientHeight === 0) {
            return;
        }

        const isLimited = !AreNear(place.Wanted, NearestTo(box, place.Wanted), _rounding);

        if (isLimited || place.IsLimited || HasFormerSize(box, place)) {
            ScrollTo(box, place.Wanted);
        }

        this._places.set(box, { ...place, Shown: ScrollOf(box), IsLimited: isLimited });
    }
}