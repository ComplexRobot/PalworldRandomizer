import { createStore } from "zustand/vanilla";
import type { Area } from "../Shared/Area.ts";
import { Clamp } from "../Shared/Clamp.ts";
import type { FollowedState } from "../Shared/FollowedState.ts";
import type { IPoint } from "../Shared/IPoint.ts";
import type { DropSpot } from "./DropSpot.ts";
import { DropSpotAt, IsOverStrip, ReorderArea } from "./DropSpots.ts";
import type { IDragAreas } from "./IDragAreas.ts";
import type { IDropTarget } from "./IDropTarget.ts";
import { IsOpen } from "./IsOpen.ts";
import type { ITabCommands } from "./ITabCommands.ts";
import type { ITabDrag } from "./ITabDrag.ts";
import type { ITabShift } from "./ITabShift.ts";
import { StripOrder } from "./StripOrder.ts";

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

/**
 * The drag of a tab. Over the strip, the tab moves with the pointer up to the edges of the strip, and StripOrder.ts
 * gives it its place. Once the pointer leaves the strip downward, the tab lies at the place that it had before the
 * drag, and a release over the pages docks it or brings it back to the middle.
 */
export class TabDrag implements ITabDrag {
    /** The tabs of the window. */
    private readonly _tabs: ITabCommands;

    /** The order of the tabs, which follows the pointer over the strip. */
    private readonly _order: StripOrder;

    /** The last press on a tab, which is or may become a drag, or null once its drag ended. */
    private _press: ITabPress | null = null;

    /** Whether the press has become a drag. */
    private _isDragging = false;

    /** Where the pointer is during a drag. */
    private _pointer: IPoint = { Left: 0, Top: 0 };

    /** Whether the pointer of the drag counts as over the strip. */
    private _isOverStrip = true;

    /** What a release does with the dragged tab, or null while it does nothing. */
    private readonly _target = createStore<IDropTarget | null>(() => null);

    /** Drags the tabs of the window. */
    public constructor(tabs: ITabCommands) {
        this._tabs = tabs;
        this._order = new StripOrder(tabs);
    }

    /** What a release does with the dragged tab, or null while it does nothing, as over the strip. */
    public get Target(): FollowedState<IDropTarget | null> {
        return this._target;
    }

    /** Whether the pointer drags a tab. */
    public get IsDragging(): boolean {
        return this._isDragging;
    }

    /** The numbers of all tabs in the order of the strip. */
    private get Ids(): readonly number[] {
        return this._tabs.State.getState().Tabs.map(tab => tab.Id);
    }

    /**
     * Takes a press of the left button at the point on the tab of the number, which takes the area. The next move makes
     * it a drag.
     */
    public Press(id: number, point: IPoint, area: Area): void {
        const ids = this.Ids;
        this._press = { TabId: id, Point: point, Area: area, IdsBefore: ids.slice(0, ids.indexOf(id)) };
        this._isDragging = false;
        this._isOverStrip = true;
    }

    /** Takes the point to which the pointer of the pressed tab moved, or where it came up. */
    public Move(point: IPoint): void {
        if (this._press === null) {
            return;
        }

        this._pointer = point;

        if (this._isDragging) {
            this._order.Move(point);
        } else {
            this._isDragging = true;
            this._order.Start(point);
        }
    }

    /** Ends the drag and leaves the tab in its place in the strip, so that no later move moves it. */
    public End(): void {
        this._press = null;
        this._isDragging = false;
        this.Aim(null);
    }

    /** Ends the drag and puts the tab back to its place before it. */
    public Cancel(): void {
        if (this._press !== null) {
            this.PutBack(this._press);
        }

        this.End();
    }

    /** Ends the drag as a release of the pointer does, which drops the tab on the pages when it is over them. */
    public Drop(): void {
        const target = this._target.getState();
        this.End();

        if (target !== null) {
            this._tabs.Drop(target);
        }
    }

    /**
     * Moves the dragged tab to the place that fits the pointer. Returns its place before and how far it lies from it,
     * or null when it lies in its place: without a drag, which closing the tab ends, and while the pointer is not over
     * the strip. Measure gives the areas during a drag.
     */
    public Follow(measure: () => IDragAreas): ITabShift | null {
        if (this._press !== null && !IsOpen(this._tabs.State.getState(), this._press.TabId)) {
            this.End();
        }

        return this._press !== null && this._isDragging ? this.FollowIn(this._press, measure()) : null;
    }

    /**
     * Moves the pressed tab in the strip while the pointer is over it, and returns how far the tab shows from its place
     * before. Over the pages, puts the tab back, aims at the spot below the pointer and returns null.
     */
    private FollowIn(press: ITabPress, areas: IDragAreas): ITabShift | null {
        const place = this.Ids.indexOf(press.TabId);
        const entry = areas.Entries[place];

        if (entry === undefined) {
            return null;
        }

        const reorderArea = ReorderArea(areas.Strip, areas.Window, press.Point);
        this._isOverStrip = IsOverStrip(this._pointer, reorderArea, areas.Window, this._isOverStrip);

        if (!this._isOverStrip) {
            this.PutBack(press);
            this.Aim(DropSpotAt(this._pointer, reorderArea, areas.Window));
            return null;
        }

        this.Aim(null);
        this._order.Follow(press.TabId, place, areas);
        return this.ShiftFrom(press, place, entry, areas.Strip);
    }

    /** How far the pressed tab shows from the entry at its place when it goes with the pointer inside the strip. */
    private ShiftFrom(press: ITabPress, place: number, entry: Area, strip: Area): ITabShift {
        const across = press.Area.left + this._pointer.Left - press.Point.Left - entry.left;
        const down = press.Area.bottom + this._pointer.Top - press.Point.Top - entry.bottom;
        return {
            Place: place,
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
        const others = this.Ids.filter(id => id !== press.TabId);
        this._tabs.Move(press.TabId, others.findLastIndex(id => press.IdsBefore.includes(id)) + 1);
    }
}