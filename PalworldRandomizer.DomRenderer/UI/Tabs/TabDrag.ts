import { createStore } from "zustand/vanilla";
import { ClickReach } from "../Shared/ClickReach.ts";
import type { FollowedState } from "../Shared/FollowedState.ts";
import type { IPoint } from "../Shared/IPoint.ts";
import type { Area } from "./Area.ts";
import type { DropSpot } from "./DropSpot.ts";
import { DropSpotAt, IsOverStrip, ReorderArea } from "./DropSpots.ts";
import type { IDropTarget } from "./IDropTarget.ts";
import type { ITabCommands } from "./ITabCommands.ts";
import type { ITabState } from "./ITabState.ts";
import { OpenTabs } from "./TabRules.ts";

/** A press of the left button on a tab. */
interface ITabPress {
    /** The number of the tab. */
    readonly TabId: number;

    /** Where the button went down. */
    readonly Point: IPoint;

    /** The area that the tab took then, whose left side and bottom are those of its entry. */
    readonly Area: Area;

    /** The numbers of the tabs that stood before the tab in the strip then. */
    readonly IdsBefore: readonly number[];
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
 * The drag of a tab. Over the strip, the tab moves with the pointer up to the edges of the strip and takes its place
 * after the entries that the pointer, or the point of the strip nearest to it, is past, but before the plus. Once the
 * pointer leaves the strip downward, the tab lies at the place that it had before the drag, and a release over the
 * pages docks it or brings it back to the middle.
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

    /** Whether the pointer of the drag counts as over the strip. */
    private _isOverStrip = true;

    /** What a release does with the dragged tab, or null while it does nothing. */
    private readonly _target = createStore<IDropTarget | null>(() => null);

    /** Drags the tabs of the window. */
    public constructor(tabs: ITabCommands) {
        this._tabs = tabs;
    }

    /** What a release does with the dragged tab, or null while it does nothing, as over the strip. */
    public get Target(): FollowedState<IDropTarget | null> {
        return this._target;
    }

    /** Whether the pointer drags a tab. */
    public get IsDragging(): boolean {
        return this._isDragging;
    }

    /** Takes a press of the left button at the point on the tab of the number, which takes the area. */
    public Press(id: number, point: IPoint, area: Area): void {
        const ids = this._tabs.State.getState().Tabs.map(tab => tab.Id);
        this._press = { TabId: id, Point: point, Area: area, IdsBefore: ids.slice(0, ids.indexOf(id)) };
        this._isDragging = false;
        this._isOverStrip = true;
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
        this.Aim(null);
    }

    /** Ends the drag as End does, and puts the tab back to its place before the drag. */
    public Cancel(): void {
        if (this._press !== null) {
            this.PutBack(this._press);
        }

        this.End();
    }

    /**
     * Ends the drag as a release of the pointer does, which docks the tab or brings it back as the target says. It also
     * selects the tab, because the press of a finger that then drags a tab does not.
     */
    public Drop(): void {
        const target = this._target.getState();
        this.End();

        if (target === null) {
            return;
        }

        const { TabId: id, Spot: spot } = target;
        this._tabs.Select(id, true);

        if (spot === "Middle") {
            this._tabs.Undock(id);
        } else {
            this._tabs.Dock(id, spot);
        }
    }

    /**
     * Moves the dragged tab to the place that fits the pointer. Returns its place before and how far it lies from it,
     * or null when it lies in its place: without a drag, which closing the tab ends, and while the pointer is not over
     * the strip. Measure gives the areas of the window, of the strip and of all its entries.
     */
    public Follow(measure: () => readonly Area[]) {
        const state = this._tabs.State.getState();

        if (!OpenTabs(state).some(tab => tab.Id === this._press?.TabId)) {
            this.End();
        }

        const press = this._press;
        const from = state.Tabs.findIndex(tab => tab.Id === press?.TabId);
        const [frame, strip, ...entries] = this._isDragging ? measure() : [];
        const entry = entries[from];

        if (press === null || frame === undefined || strip === undefined || entry === undefined) {
            return null;
        }

        const reorderArea = ReorderArea(strip, frame, press.Point);
        this._isOverStrip = IsOverStrip(this._pointer, reorderArea, frame, this._isOverStrip);

        if (!this._isOverStrip) {
            this.PutBack(press);
            this.Aim(DropSpotAt(this._pointer, reorderArea, frame));
            return null;
        }

        this.Aim(null);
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

    /** Notes that a release brings the dragged tab to the spot, or does nothing for null. */
    private Aim(spot: DropSpot | null): void {
        const id = this._press?.TabId;
        const target = id === undefined || spot === null ? null : { TabId: id, Spot: spot };
        const present = this._target.getState();

        if (target?.TabId !== present?.TabId || target?.Spot !== present?.Spot) {
            this._target.setState(target, true);
        }
    }

    /** Moves the pressed tab after the last of the tabs that stood before it at the press. */
    private PutBack(press: ITabPress): void {
        const others = this._tabs.State.getState().Tabs.map(tab => tab.Id).filter(id => id !== press.TabId);
        this._tabs.Move(press.TabId, others.findLastIndex(id => press.IdsBefore.includes(id)) + 1);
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