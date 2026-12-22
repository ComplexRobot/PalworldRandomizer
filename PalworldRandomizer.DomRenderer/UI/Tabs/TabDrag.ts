import type { ITabCommands } from "./ITabCommands.ts";

/** A point in the window, in pixels from its top left corner. */
interface IPoint {
    /** The distance from the left side of the window. */
    readonly Left: number;

    /** The distance from the top of the window. */
    readonly Top: number;
}

/** The sides of the area that an entry of the strip takes in the window. */
type EntryArea = Readonly<Pick<DOMRect, "left" | "top" | "right" | "bottom">>;

/** A press of the left button on a tab. */
interface ITabPress {
    /** The number of the tab. */
    readonly TabId: number;

    /** Where the button went down. */
    readonly Point: IPoint;
}

/** How far the pointer moves from the press on a tab, across or down, before the press becomes a drag. */
const _dragThreshold = 4;

/** The larger of the distances between the points across and down. */
function Distance(first: IPoint, second: IPoint): number {
    return Math.max(Math.abs(first.Left - second.Left), Math.abs(first.Top - second.Top));
}

/** Whether the area holds the point, with its left side and its top but without its right side and its bottom. */
function Contains(area: EntryArea, point: IPoint): boolean {
    return point.Left >= area.left && point.Left < area.right && point.Top >= area.top && point.Top < area.bottom;
}

/**
 * The drag of a tab in the strip. The tab takes its new place while the button is still down: before or after the entry
 * under the pointer, by the half of the entry that the pointer is in, and the last place over the plus.
 */
export class TabDrag {
    /** The tabs of the window. */
    private readonly _tabs: ITabCommands;

    /** The press that is or may become a drag, or null while no button is down on a tab. */
    private _press: ITabPress | null = null;

    /** Whether the pointer has moved far enough for the press to be a drag. */
    private _isDragging = false;

    /** Drags the tabs of the window. */
    public constructor(tabs: ITabCommands) {
        this._tabs = tabs;
    }

    /** Takes a press of the left button at the point on the tab of the number, which may become a drag. */
    public Press(id: number, point: IPoint): void {
        this._press = { TabId: id, Point: point };
        this._isDragging = false;
    }

    /**
     * Takes a move of the pointer to the point and returns whether it drags a tab. A move with the left button up, or
     * after the pressed tab closed, ends the drag. A move that drags calls measure for the areas of the entries: the
     * tabs with the closed ones, in the order of the strip, and then the plus.
     */
    public Move(point: IPoint, isLeftButtonDown: boolean, measure: () => readonly EntryArea[]): boolean {
        const press = this._press;

        if (press === null || !isLeftButtonDown || !this.IsOpen(press.TabId)) {
            this.End();
            return false;
        }

        this._isDragging ||= Distance(point, press.Point) >= _dragThreshold;

        if (this._isDragging) {
            this.MoveTab(press.TabId, point, measure());
        }

        return this._isDragging;
    }

    /** Ends the drag, and the press that could still become one, so that no later move moves a tab. */
    public End(): void {
        this._press = null;
        this._isDragging = false;
    }

    /** Whether the tab of the number is open. */
    private IsOpen(id: number): boolean {
        const state = this._tabs.State.getState();
        return state.Tabs.some(tab => tab.Id === id) && !state.ClosedIds.includes(id);
    }

    /** Moves the tab of the number to the place that the entry under the point gives it, if the point is on one. */
    private MoveTab(id: number, point: IPoint, entries: readonly EntryArea[]): void {
        const tabs = this._tabs.State.getState().Tabs;
        const from = tabs.findIndex(tab => tab.Id === id);
        const target = entries.findIndex(entry => Contains(entry, point));
        const area = entries[target];

        if (area === undefined || target === from) {
            return;
        }

        const isPastMiddle = target < tabs.length && point.Left >= (area.left + area.right) / 2;
        const slot = isPastMiddle ? target + 1 : target;
        this._tabs.Move(id, slot > from ? slot - 1 : slot);
    }
}