import type { ArrangementChange } from "../Docking/ArrangementChange.ts";
import type { Edge } from "../Docking/Edge.ts";
import type { HistoryChange } from "../History/HistoryChange.ts";
import type { PageName } from "../Pages/PageName.ts";
import type { FollowedState } from "../Shared/FollowedState.ts";
import type { IDropTarget } from "./IDropTarget.ts";
import type { ITabState } from "./ITabState.ts";

/**
 * The tabs of the window, as components follow them, and what the user can do to them. The page of a tab that a command
 * selects comes into view, unless the command leaves the window in place.
 */
export interface ITabCommands {
    /** The state of the tabs, which only the commands change. */
    readonly State: FollowedState<ITabState>;

    /** Adds a tab after the others and selects it. */
    Add(): void;

    /** Selects the first open tab that shows the Settings page, or adds one after the others when none does. */
    OpenSettings(): void;

    /** Selects the tab of the number. */
    Select(id: number, staysInPlace?: boolean): void;

    /** Selects the tab whose page the user clicked in or moved the focus into. The window stays in place. */
    Use(id: number): void;

    /** Selects the open tab at the place, counted from 0, or does nothing when fewer are open. */
    SelectAt(place: number): void;

    /** Selects the open tab after the selected one, and after the last one the first. */
    SelectNext(): void;

    /** Selects the open tab before the selected one, and before the first one the last. */
    SelectPrevious(): void;

    /** Closes the tab of the number, by default the selected one, which can come back for a while. */
    Close(id?: number, staysInPlace?: boolean): void;

    /** Brings back the closed tab of the number, by default the one closed last. */
    Restore(id?: number, staysInPlace?: boolean): void;

    /** Moves the tab of the number to the place among the tabs of the strip, counted from 0. */
    Move(id: number, place: number): void;

    /**
     * Moves the tab of the number by the places in the strip to the right, below 0 for the left, or does nothing when
     * the strip ends before.
     */
    MoveBy(id: number, places: number): void;

    /**
     * Docks the tab of the number at the edge of the window, outside the tabs that are docked there already. The page
     * in use stays in use. A new tab opens in the middle when no other tab is left there.
     */
    Dock(id: number, edge: Edge): void;

    /**
     * Brings the docked tab of the number back to the middle and selects it, so that its page shows there. The window
     * stays in place.
     */
    Undock(id: number): void;

    /**
     * Selects the tab that the user drops on the pages, because the press of a finger that then drags a tab does not,
     * and docks it or brings it back to the middle as the target says. The window stays in place.
     */
    Drop(target: IDropTarget): void;

    /** Makes the change to the sizes in the arrangement of the pages that show, as OpenArrangement gives it. */
    ChangePageSizes(change: ArrangementChange): void;

    /** Puts the text into the search box of the tab of the number. */
    SearchIn(id: number, text: string): void;

    /** Opens the page in the tab of the number, in the place of the present page and its history. */
    OpenPage(id: number, page: PageName): void;

    /** Changes the history of the page in the tab of the number. */
    ChangeHistory(id: number, change: HistoryChange): void;

    /**
     * Changes the arrangement of the page in the tab of the number. The page then opens with it in other tabs, unless
     * the change is a passing one of a drag that goes on.
     */
    ChangeArrangement(id: number, change: ArrangementChange, isPassing?: boolean): void;
}