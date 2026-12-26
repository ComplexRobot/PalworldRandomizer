import { ClickReach } from "../Shared/ClickReach.ts";
import type { IPoint } from "../Shared/IPoint.ts";
import type { ITabCommands } from "./ITabCommands.ts";
import type { ITabState } from "./ITabState.ts";
import { OpenTabs } from "./TabRules.ts";

/** The sides of the area that the strip or a part of it takes in the window. */
type Area = Readonly<Pick<DOMRect, "left" | "top" | "right" | "bottom">>;

/** A press of the left button on a tab. */
interface ITabPress {
    /** The number of the tab. */
    readonly TabId: number;

    /** Where the button went down. */
    readonly Point: IPoint;

    /** The area that the tab took then, whose left side and bottom are those of its entry. */
    readonly Area: Area;
}

/** How far the pointer moves during a drag, across or down, before the order of the tabs follows it again. */
const _orderStep = 4;

/** The larger of the distances between the points across and down. */
function Distance(first: IPoint, second: IPoint): number {
    return Math.max(Math.abs(first.Left - second.Left), Math.abs(first.Top - second.Top));
}

/** The number from the least to the most that is nearest to the value. */
function Clamp(value: number, least: number, most: number): number {
    return Math.min(Math.max(value, least), most);
}

/** Whether the point lies in a row below the entry, or in the row of the entry and not before its middle. */
function IsPast(entry: Area, left: number, top: number): boolean {
    return top >= entry.bottom || (top >= entry.top && left >= (entry.left + entry.right) / 2);
}

/**
 * The drag of a tab in the strip. The tab moves with the pointer up to the edges of the strip and takes its place after
 * the entries that the pointer, or the point of the strip nearest to it, is past, but before the plus.
 */
export class TabDrag {
    /** The tabs of the window. */
    private readonly _tabs: ITabCommands;

    /** The press that is or may become a drag, or null while no button is down on a tab. */
    private _press: ITabPress | null = null;

    /** Whether the pointer has moved far enough for the press to be a drag. */
    private _isDragging = false;

    /** Where the pointer is during a press on a tab. */
    private _pointer: IPoint = { Left: 0, Top: 0 };

    /** Where the pointer was when the order last followed it, in steps, so that no two tabs swap at each pixel. */
    private _orderPoint = this._pointer;

    /** The places that the dragged tab had since anything but its own moves last changed where it belongs. */
    private readonly _triedPlaces = new Set<number>();

    /** The state of the tabs when the dragged tab last took its place, or null before that. */
    private _lastState: ITabState | null = null;

    /** The top of the strip then, which changes when the window scrolls. */
    private _lastTop = 0;

    /** Drags the tabs of the window. */
    public constructor(tabs: ITabCommands) {
        this._tabs = tabs;
    }

    /** Takes a press of the left button at the point on the tab of the number, which takes the area. */
    public Press(id: number, point: IPoint, area: Area): void {
        this._press = { TabId: id, Point: point, Area: area };
        this._isDragging = false;
        this._orderPoint = point;
        this._triedPlaces.clear();
    }

    /**
     * Takes a move of the pointer to the point and returns whether it drags a tab. A move with the left button up ends
     * the drag.
     */
    public Move(point: IPoint, isLeftButtonDown: boolean): boolean {
        if (this._press === null || !isLeftButtonDown) {
            this.End();
            return false;
        }

        this._pointer = point;
        const distance = Distance(point, this._orderPoint);

        if (this._isDragging ? distance >= _orderStep : distance > ClickReach) {
            this._isDragging = true;
            this._orderPoint = point;
            this._triedPlaces.clear();
        }

        return this._isDragging;
    }

    /** Ends the drag, and the press that could still become one, so that no later move moves a tab. */
    public End(): void {
        this._press = null;
        this._isDragging = false;
    }

    /**
     * Moves the dragged tab to the place that fits the pointer. Returns its place before and how far it lies from it,
     * or null without a drag, which closing the tab ends. Measure gives the areas of the strip and of all its entries.
     */
    public Follow(measure: () => readonly Area[]) {
        const state = this._tabs.State.getState();
        const press = OpenTabs(state).some(tab => tab.Id === this._press?.TabId) ? this._press : null;
        this._press = press;
        const from = state.Tabs.findIndex(tab => tab.Id === press?.TabId);
        const [strip, ...entries] = this._isDragging ? measure() : [];
        const entry = entries[from];

        if (press === null || strip === undefined || entry === undefined) {
            return null;
        }

        const left = Clamp(this._orderPoint.Left, strip.left, strip.right - 1);
        const top = Clamp(this._orderPoint.Top, strip.top, strip.bottom - 1);
        const passed = entries.slice(0, -1).filter(other => other !== entry && IsPast(other, left, top));
        this.MoveOnce(press.TabId, from, passed.length, strip.top);
        const across = press.Area.left + this._pointer.Left - press.Point.Left - entry.left;
        const down = press.Area.bottom + this._pointer.Top - press.Point.Top - entry.bottom;
        return {
            Place: from,
            Left: Clamp(across, strip.left - entry.left, strip.right - entry.right),
            Top: Clamp(down, strip.top - entry.top, strip.bottom - entry.bottom),
        };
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