import type { Area } from "../Shared/Area.ts";
import { Clamp } from "../Shared/Clamp.ts";
import { Distance, type IPoint } from "../Shared/IPoint.ts";
import type { IDragAreas } from "./IDragAreas.ts";
import type { ITabCommands } from "./ITabCommands.ts";
import type { ITabState } from "./ITabState.ts";

/** How far the pointer moves during a drag, across or down, before the order of the tabs follows it again. */
const _orderStep = 4;

/** Whether the point lies in a row below the entry, or in the row of the entry and not before its middle. */
function IsPast(entry: Area, left: number, top: number): boolean {
    return top >= entry.bottom || (top >= entry.top && left >= (entry.left + entry.right) / 2);
}

/**
 * The order of the tabs in the strip while the user drags one of them. The tab takes its place after the entries that
 * the pointer, or the point of the strip nearest to it, is past, but before the plus.
 */
export class StripOrder {
    /** The tabs of the window. */
    private readonly _tabs: Pick<ITabCommands, "State" | "Move">;

    /** Where the pointer was when the order last followed it, in steps, so that no two tabs swap at each pixel. */
    private _point: IPoint = { Left: 0, Top: 0 };

    /** The places that the dragged tab had since anything but its own moves last changed where it belongs. */
    private readonly _triedPlaces = new Set<number>();

    /** The state of the tabs when the dragged tab last took its place, or null before that. */
    private _lastState: ITabState | null = null;

    /** The top of the strip then, which changes when the window scrolls. */
    private _lastTop = 0;

    /** Orders the tabs of the window. */
    public constructor(tabs: Pick<ITabCommands, "State" | "Move">) {
        this._tabs = tabs;
    }

    /** Lets the order follow the pointer to the point, at which a drag starts or goes on. */
    public Start(point: IPoint): void {
        this._point = point;
        this._triedPlaces.clear();
    }

    /** Lets the order follow the pointer to the point once this is far enough from where the order last followed it. */
    public Move(point: IPoint): void {
        if (Distance(point, this._point) >= _orderStep) {
            this.Start(point);
        }
    }

    /** Moves the dragged tab of the number from its place in the strip to the one that fits the pointer. */
    public Follow(id: number, from: number, { Strip: strip, Entries: entries }: IDragAreas): void {
        const left = Clamp(this._point.Left, strip.left, strip.right - 1);
        const top = Clamp(this._point.Top, strip.top, strip.bottom - 1);
        const passed = entries.slice(0, -1).filter((entry, place) => place !== from && IsPast(entry, left, top));
        this.MoveOnce(id, from, passed.length, strip.top);
    }

    /**
     * Moves the tab from its place to the other one, unless it was there since anything but its own moves last changed
     * where it belongs. When only one of two orders shows the scroll bar of the window, each can ask for the other
     * without end.
     */
    private MoveOnce(id: number, from: number, to: number, stripTop: number): void {
        if (this._lastState !== this._tabs.State.getState() || this._lastTop !== stripTop) {
            this._triedPlaces.clear();
        }

        this._triedPlaces.add(from);

        if (!this._triedPlaces.has(to)) {
            this._tabs.Move(id, to);
        }

        this._lastState = this._tabs.State.getState();
        this._lastTop = stripTop;
    }
}