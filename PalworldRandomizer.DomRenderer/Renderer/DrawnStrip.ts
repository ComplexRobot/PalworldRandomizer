import type { Operation } from "../Wire/UpdateOperations.ts";
import type { IReleasable } from "./DrawnNodes.ts";
import type { IDrawing } from "./IDrawing.ts";
import { ElementOf, PlaceInOrder, ShapeSelector } from "./NodeElements.ts";
import { PointerButtonOf } from "./PointerButtonNames.ts";
import { IsByPointer } from "./PointerClicks.ts";
import { FocusNear, ListenToKeys } from "./StripKeyboard.ts";

/** The operation that gives the place of each entry of a tab strip, the height of the strip and its trailing node. */
type PlacesOperation = Extract<Operation, { readonly Kind: "SetPlaces" }>;

/** A point in a tab strip, from the top left corner of the strip. */
interface IStripPoint {
    /** The distance of the point from the left side of the strip. */
    readonly Left: number;

    /** The distance of the point from the top of the strip. */
    readonly Top: number;
}

/** The width and the height of an element with its margins. */
interface IOuterSize {
    /** The width with the left and the right margin. */
    readonly Width: number;

    /** The height with the top and the bottom margin. */
    readonly Height: number;
}

/** The bit of the property buttons of a mouse event that is set while the left button is down. */
const _leftButtonBit = 1;

/**
 * The custom properties of the root element that hold the room that a desktop host keeps for its window buttons at the
 * left and the right end of the first row, each as a length in pixels.
 */
const _windowButtonRoomProperties = {
    Left: "--window-button-room-left",
    Right: "--window-button-room-right",
} as const;

/** The length of a computed style value that is empty, such as a margin or a room that nothing declares. */
const _noLength = 0;

/** The top of the first row of a strip, where the leading and the trailing node sit. */
const _firstRowTop = 0;

/** The unit of the lengths of the inline geometry. */
const _pixels = "px";

/** The value of position that makes the strip the box from whose top left corner the places of its parts count. */
const _relative = "relative";

/** The value of position that takes a part of the strip out of the flow, to the place that the strip gives it. */
const _absolute = "absolute";

/** The width at which a part of the strip shows its content without wrapping, the width that the strip measures. */
const _naturalWidth = "max-content";

/** The value of display that gives the list of the entries no box, so that the entries sit in the box of the strip. */
const _noBox = "contents";

/** The event of the font set of a document that fires when fonts finished loading. */
const _fontsLoaded = "loadingdone";

/** The name of the DOMException that setPointerCapture throws for a pointer that is not down. */
const _inactivePointer = "NotFoundError";

/** The selector of the nodes that take a press themselves, whose presses the strip does not report. */
const _controlSelector = ShapeSelector(["Button", "PopUp", "PopUpList", "ListRow", "TextBox"]);

/** The length in pixels as a value of a CSS property. */
function Pixels(length: number): string {
    return `${String(length)}${_pixels}`;
}

/** The pixels of a computed length, or none when the value is empty. */
function PixelsOf(length: string): number {
    const trimmed = length.trim();
    return trimmed === "" ? _noLength : Number.parseFloat(trimmed);
}

/** The attribute that marks a strip as busy until presentation has placed its entries at the sizes they have now. */
const _busyAttribute = "aria-busy";

/** Moves the element, which the strip took out of the flow, to the left and the top in the strip. */
function MoveTo(element: HTMLElement, left: number, top: number): void {
    element.style.left = Pixels(left);
    element.style.top = Pixels(top);
}

/** Takes the element out of the flow at its natural width, so that the strip measures it and puts it at its place. */
export function MakeMovable(element: HTMLElement): void {
    element.style.position = _absolute;
    element.style.width = _naturalWidth;
}

/**
 * The drawn tab strip of a node. It puts the entries, the leading node and the trailing node at the places that
 * presentation gives, measures them again whenever the strip, an entry or an end resizes, the entries change or fonts
 * finish loading, and reports the presses, moves and releases of the pointer in the strip and the clicks on an entry
 * that came without a press of the pointer.
 */
export class DrawnStrip implements IReleasable {
    /** The number of the strip node. */
    private readonly _node: number;

    /** What the strip draws with and reports to. */
    private readonly _drawing: IDrawing;

    /** The element of the strip, whose top left corner the places and the points count from. */
    private readonly _element: HTMLElement;

    /** The element of the node before the first entry, in the first row. */
    private readonly _leading: HTMLElement;

    /** The element of the node at the right end of the first row. */
    private readonly _trailing: HTMLElement;

    /** The window of the document of the strip. */
    private readonly _window: Window & typeof globalThis;

    /** The observer of the sizes of the strip, its ends and its entries. */
    private readonly _observer: ResizeObserver;

    /** Takes the listener off the font set of the document of the strip. */
    private readonly _stopFollowingFonts: () => void;

    /** The entry nodes in their order. */
    private _entries: readonly number[] = [];

    /** The size of each entry in the place that presentation gave it last, by the number of the entry. */
    private _placedSizes: ReadonlyMap<number, IOuterSize> = new Map<number, IOuterSize>();

    /** The pointer that went down in the strip last, or undefined before the first. */
    private _pointer: number | undefined;

    /** Whether a pointer made the last press in the strip, which acts on the press and not on the click after it. */
    private _pressedByPointer = false;

    /**
     * Lays out the drawn strip node with its leading and trailing elements as a box from which the places count,
     * observes their sizes and the fonts, and listens to the pointer, the clicks and the keys in the strip.
     */
    public constructor(node: number, drawing: IDrawing, leading: HTMLElement, trailing: HTMLElement) {
        const element = ElementOf(drawing, node);
        const view = element.ownerDocument.defaultView;

        if (view === null) {
            throw new Error(`The document of strip ${String(node)} has no window`);
        }

        this._node = node;
        this._drawing = drawing;
        this._element = element;
        this._leading = leading;
        this._trailing = trailing;
        this._window = view;
        element.style.position = _relative;
        drawing.Nodes.Get(node).Holder.style.display = _noBox;
        MakeMovable(leading);
        MakeMovable(trailing);
        leading.style.top = Pixels(_firstRowTop);
        trailing.style.top = Pixels(_firstRowTop);
        const fonts = element.ownerDocument.fonts;
        /** Measures the strip and reports the measurement. */
        const measure = (): void => {
            this.Measure();
        };
        this._observer = new view.ResizeObserver(measure);
        this.Observe();
        fonts.addEventListener(_fontsLoaded, measure);
        this._stopFollowingFonts = () => {
            fonts.removeEventListener(_fontsLoaded, measure);
        };
        this.ListenToPointer();
        this.MarkBusy();
        drawing.Nodes.Listen(node, "click", event => {
            this.ReportClick(event);
        });
        ListenToKeys(drawing, node);
    }

    /**
     * Puts the entries into the strip in their order and observes their sizes. When the entry with the keyboard focus
     * is not among them, the focus moves to a neighbor of it.
     */
    public SetEntries(entries: readonly number[]): void {
        const place = this._entries.findIndex(entry =>
            ElementOf(this._drawing, entry).contains(this._element.ownerDocument.activeElement));
        const focused = this._entries[place];
        const elements = entries.map(entry => ElementOf(this._drawing, entry));
        PlaceInOrder(this._drawing.Nodes.Get(this._node).Holder, elements);
        this._entries = entries;
        this.Observe();
        this.MarkBusy();

        if (focused !== undefined && !entries.includes(focused)) {
            FocusNear(this._drawing, entries, place);
        }
    }

    /**
     * Gives the strip the height of the places, moves each entry to the left and the top of its place and the trailing
     * node to its left side. Each entry keeps its natural size, which is the size of its place, so that the observer
     * sees a later change of its content.
     */
    public Place(places: PlacesOperation): void {
        this._element.style.height = Pixels(places.Height);
        places.Places.forEach(place => {
            MoveTo(ElementOf(this._drawing, place.Node), place.Left, place.Top);
        });
        this._trailing.style.left = Pixels(places.TrailingLeft);
        this._placedSizes = new Map(places.Places.map(place => [place.Node, place]));
        this.MarkBusy();
    }

    /**
     * Captures the pointer that went down in the strip last, so that the strip gets its moves and its release until
     * the capture ends. Reports the capture lost when that pointer is no longer down or no pointer went down.
     */
    public CapturePointer(): void {
        if (this._pointer === undefined) {
            this.ReportCaptureLost();
            return;
        }

        try {
            this._element.setPointerCapture(this._pointer);
        } catch (error: unknown) {
            if (!(error instanceof this._window.DOMException) || error.name !== _inactivePointer) {
                throw error;
            }

            this.ReportCaptureLost();
        }
    }

    /** Stops observing the sizes and the fonts. */
    public Release(): void {
        this._observer.disconnect();
        this._stopFollowingFonts();
    }

    /**
     * Marks the strip as busy while it has no entry or an entry has no place or another size than in its place, and
     * takes the mark off otherwise.
     */
    private MarkBusy(): void {
        const isPlaced = this._entries.length > 0 && this._entries.every(entry => {
            const size = this.OuterSize(ElementOf(this._drawing, entry));
            const placed = this._placedSizes.get(entry);
            return placed?.Width === size.Width && placed.Height === size.Height;
        });

        if (isPlaced) {
            this._element.removeAttribute(_busyAttribute);
        } else {
            this._element.setAttribute(_busyAttribute, "true");
        }
    }

    /** Observes the sizes of the strip, its ends and its entries, and no other element. */
    private Observe(): void {
        const entries = this._entries.map(entry => ElementOf(this._drawing, entry));
        this._observer.disconnect();
        [this._element, this._leading, this._trailing, ...entries].forEach(part => {
            this._observer.observe(part);
        });
    }

    /**
     * Reports the width of the strip, the size of each entry in the order of the entries, the room for the window
     * buttons and the widths of the leading and the trailing node. The size of an entry or an end holds its margins,
     * since the margins move it within the room that presentation gives it.
     */
    private Measure(): void {
        const leading = this.OuterSize(this._leading);
        const trailing = this.OuterSize(this._trailing);
        this._drawing.Report({
            Kind: "StripMeasured",
            Node: this._node,
            Width: this._element.getBoundingClientRect().width,
            Entries: this._entries.map(entry => ({ Node: entry, ...this.OuterSize(ElementOf(this._drawing, entry)) })),
            WindowButtonsLeft: this.WindowButtonRoom(_windowButtonRoomProperties.Left),
            WindowButtonsRight: this.WindowButtonRoom(_windowButtonRoomProperties.Right),
            LeadingWidth: leading.Width,
            TrailingWidth: trailing.Width,
        });
        this.MarkBusy();
    }

    /** The width and the height of the element with its margins, which is the room that it takes in the strip. */
    private OuterSize(element: HTMLElement): IOuterSize {
        const box = element.getBoundingClientRect();
        const style = this._window.getComputedStyle(element);
        return {
            Width: box.width + PixelsOf(style.marginLeft) + PixelsOf(style.marginRight),
            Height: box.height + PixelsOf(style.marginTop) + PixelsOf(style.marginBottom),
        };
    }

    /** The room for the window buttons that the custom property of the root element gives, in pixels. */
    private WindowButtonRoom(property: string): number {
        const root = this._element.ownerDocument.documentElement;
        return PixelsOf(this._window.getComputedStyle(root).getPropertyValue(property));
    }

    /**
     * Notes each pointer that goes down in the strip, and reports each press of a pointer button that no control in
     * the strip takes, each move, each release and the loss of the capture.
     */
    private ListenToPointer(): void {
        const nodes = this._drawing.Nodes;
        nodes.Listen(this._node, "pointerdown", event => {
            this._pointer = event.pointerId;
        });
        nodes.Listen(this._node, "mousedown", event => {
            this.ReportPress(event);
        });
        nodes.Listen(this._node, "mousemove", event => {
            this.ReportMove(event);
        });
        nodes.Listen(this._node, "mouseup", event => {
            this.ReportRelease(event);
        });
        nodes.Listen(this._node, "lostpointercapture", () => {
            this.ReportCaptureLost();
        });
    }

    /**
     * Notes whether a pointer made the press that the mouse event tells of, and reports such a press of a pointer
     * button, unless a control in the strip takes it.
     */
    private ReportPress(event: MouseEvent): void {
        const button = PointerButtonOf(event);
        this._pressedByPointer = IsByPointer(event);

        if (this._pressedByPointer && button !== undefined && !this.IsOnControl(event)) {
            this._drawing.Report({
                Kind: "StripPressed",
                Node: this._node,
                PointerButton: button,
                ...this.PointOf(event),
                ClickCount: event.detail,
            });
        }
    }

    /**
     * Reports the click on an entry by the keyboard or by assistive technology, unless a control in the strip takes it.
     * A click by the pointer follows the press that ReportPress reported.
     */
    private ReportClick(event: MouseEvent): void {
        if ((this._pressedByPointer && IsByPointer(event)) || this.IsOnControl(event)) {
            return;
        }

        const path = event.composedPath();
        const entry = this._entries.find(candidate => path.includes(ElementOf(this._drawing, candidate)));

        if (entry !== undefined) {
            this._drawing.Report({ Kind: "Clicked", Node: entry });
        }
    }

    /** Reports the move of the pointer that the mouse event tells of, with whether the left button is down. */
    private ReportMove(event: MouseEvent): void {
        this._drawing.Report({
            Kind: "StripMoved",
            Node: this._node,
            ...this.PointOf(event),
            LeftButtonDown: (event.buttons & _leftButtonBit) !== 0,
        });
    }

    /** Reports the release of a pointer button that the mouse event tells of. */
    private ReportRelease(event: MouseEvent): void {
        const button = PointerButtonOf(event);

        if (button !== undefined) {
            this._drawing.Report({
                Kind: "StripReleased",
                Node: this._node,
                PointerButton: button,
                ...this.PointOf(event),
            });
        }
    }

    /** The point of the mouse event in the strip. */
    private PointOf(event: MouseEvent): IStripPoint {
        const box = this._element.getBoundingClientRect();
        return { Left: event.clientX - box.left, Top: event.clientY - box.top };
    }

    /** Whether the mouse event happened on a control in the strip, which takes the press itself. */
    private IsOnControl(event: MouseEvent): boolean {
        const target = event.target;
        const control = target instanceof this._window.Element ? target.closest(_controlSelector) : null;
        return control !== null && this._element.contains(control);
    }

    /** Reports that the strip lost the capture of the pointer or could not take it. */
    private ReportCaptureLost(): void {
        this._drawing.Report({ Kind: "StripCaptureLost", Node: this._node });
    }
}