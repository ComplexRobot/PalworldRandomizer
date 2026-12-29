import { Distance, type IPoint } from "../Shared/IPoint.ts";
import type { IScrolledSize } from "./IScrolledSize.ts";
import type { IScrollPlace } from "./IScrollPlace.ts";
import { FittedPlace, PlaceAt, ReopenedPlace } from "./ScrollRules.ts";

/** The position of an element that the user has not scrolled. */
const _start: IPoint = { Left: 0, Top: 0 };

/** An element and the name of the content that it shows. */
interface IShownContent {
    /** The element, which scrolls. */
    readonly Box: Element;

    /** The name of the content, by which its place is kept while the element shows another one. */
    readonly Name: string;
}

/** The size of the element and that of its content. */
function SizeOf(box: Element): IScrolledSize {
    return {
        Width: box.clientWidth,
        Height: box.clientHeight,
        ContentWidth: box.scrollWidth,
        ContentHeight: box.scrollHeight,
    };
}

/** How far the element is scrolled. */
function ScrollOf(box: Element): IPoint {
    return { Left: box.scrollLeft, Top: box.scrollTop };
}

/** Scrolls the element to the position, or as near to it as it can. An element that is there already gets no call. */
function ScrollTo(box: Element, position: IPoint): void {
    if (Distance(ScrollOf(box), position) > 0) {
        box.scrollLeft = position.Left;
        box.scrollTop = position.Top;
    }
}

/**
 * The places to which the user scrolled the pages of a tab and the elements in them. A browser moves the content of an
 * element that grows past the end of this content, and leaves it there when the element shrinks again. So an element
 * that has its former size again goes back to the place of the user, and meanwhile shows the nearest one. A new scroll
 * by the user takes the place of the former one. ScrollRules.ts decides this. An element that left the document is
 * forgotten, but not the place of a content with a name, such as a category, which any element can show again.
 */
export class ScrollPlaces {
    /** The place of each element that the user scrolled, and of the page. */
    private readonly _places = new Map<Element, IScrollPlace>();

    /** The place at which the user left each content that has a name, by that name. */
    private readonly _contents = new Map<string, IScrollPlace>();

    /** The content with a name that shows, or null while none does. */
    private _shown: IShownContent | null = null;

    /** Watches the sizes of the known elements while a page is on the screen, or null while none is. */
    private _observer: ResizeObserver | null = null;

    /**
     * Brings the page, which came on the screen, and the elements in it back to their places, and notes their places
     * until the returned call.
     */
    public Keep(page: HTMLElement): () => void {
        const watch = new window.AbortController();
        const observer = new ResizeObserver(entries => {
            entries.forEach(({ target: box }) => {
                if (box.isConnected) {
                    this.Fit(box);
                } else {
                    this._places.delete(box);
                    observer.unobserve(box);
                }
            });
        });

        /** Notes where the element is scrolled, and watches the size of a new one. */
        const note = (box: Element): void => {
            if (!this._places.has(box)) {
                observer.observe(box);
            }

            this.Note(box);
        };
        this._observer = observer;
        this.ShowAgain(observer);
        note(page);
        page.addEventListener("scroll", event => {
            if (event.target instanceof Element) {
                note(event.target);
            }
        }, { capture: true, signal: watch.signal });
        return () => {
            Array.from(this._places.keys()).forEach(box => {
                this.Note(box);
            });
            observer.disconnect();
            this._observer = null;
            watch.abort();
        };
    }

    /**
     * Scrolls the element, which now shows the content of the name, to where the user left this content, or to the top
     * at its first time. Content without a name always shows from its top. The elements in the content go back to their
     * places too, because a browser can forget these while the content is hidden. The content that shows already stays
     * where it is.
     */
    public ShowContent(box: Element, name: string | null): void {
        if (name !== null && this._shown?.Box === box && this._shown.Name === name) {
            return;
        }

        this.KeepContent();
        this._shown = name === null ? null : { Box: box, Name: name };
        const former = name === null ? undefined : this._contents.get(name);
        ScrollTo(box, former?.Wanted ?? _start);
        this._places.set(box, former === undefined ? PlaceAt(ScrollOf(box), SizeOf(box))
            : ReopenedPlace(former, SizeOf(box), ScrollOf(box)));
        this._observer?.observe(box);
        this._places.forEach((place, inner) => {
            if (inner !== box && box.contains(inner)) {
                this.Return(inner, place);
            }
        });
    }

    /** Keeps the last known place of the content that shows under its name. */
    private KeepContent(): void {
        const place = this._shown === null ? undefined : this._places.get(this._shown.Box);

        if (this._shown !== null && place !== undefined) {
            this._contents.set(this._shown.Name, place);
        }
    }

    /** Scrolls each known element to where it was when its page left the screen, and forgets those that are gone. */
    private ShowAgain(observer: ResizeObserver): void {
        this._places.forEach((place, box) => {
            if (box.isConnected) {
                this.Return(box, place);
                observer.observe(box);
            } else {
                this._places.delete(box);
            }
        });
    }

    /** Scrolls the element, which shows again, to its place. */
    private Return(box: Element, place: IScrollPlace): void {
        ScrollTo(box, place.Shown);
        this.Fit(box);
    }

    /** Notes where the element is scrolled, as the place of the user unless the browser put it there. */
    private Note(box: Element): void {
        this._places.set(box, PlaceAt(ScrollOf(box), SizeOf(box), this._places.get(box)));
    }

    /**
     * Scrolls the element, whose size changed, to the position that it has to show now. An element without a size shows
     * nothing and keeps its place.
     */
    private Fit(box: Element): void {
        const place = this._places.get(box);

        if (place !== undefined && box.clientHeight > 0) {
            const fitted = FittedPlace(place, SizeOf(box), ScrollOf(box));
            ScrollTo(box, fitted.Shown);
            this._places.set(box, { ...fitted, Shown: ScrollOf(box) });
        }
    }
}