import { createStore, type StoreApi } from "zustand/vanilla";
import type { ArrangementChange } from "../Docking/ArrangementChange.ts";
import type { Edge } from "../Docking/Edge.ts";
import type { HistoryChange } from "../History/HistoryChange.ts";
import type { PageName } from "../Pages/PageName.ts";
import { Timers } from "../Shared/Timers.ts";
import { DockTab, DropTab, UndockTab } from "./DockRules.ts";
import type { IDropTarget } from "./IDropTarget.ts";
import type { ITabCommands } from "./ITabCommands.ts";
import type { ITabState } from "./ITabState.ts";
import { OpenSettings } from "./OpenSettings.ts";
import { ChangePageSizes } from "./PageSizes.ts";
import type { TabChange } from "./TabChange.ts";
import {
    AddTab, ChangeArrangement, ChangeHistory, CloseTab, FirstTab, ForgetTab, InPlace, MoveTab, MoveTabBy, OpenPage,
    RestoreTab, SearchIn, SelectNextTab, SelectPreviousTab, SelectTab, SelectTabAt, UseTab,
} from "./TabRules.ts";

/** The milliseconds for which a closed tab can come back. */
export const ClosedTabMilliseconds = 30_000;

/** The tabs of one window. */
export class TabCommands implements ITabCommands {
    /** The state of the tabs. */
    private readonly _store: StoreApi<ITabState> = createStore(FirstTab);

    /** The timer of each closed tab that can still come back, by the number of the tab. */
    private readonly _timers = new Timers();

    /** The state of the tabs, which only the commands change. */
    public get State(): ITabCommands["State"] {
        return this._store;
    }

    /** Adds a tab after the others and selects it. */
    public Add(): void {
        this._store.setState(AddTab);
    }

    /** Selects the first open tab that shows the Settings page, or adds one after the others when none does. */
    public OpenSettings(): void {
        this._store.setState(OpenSettings);
    }

    /** Selects the tab of the number. */
    public Select(id: number, staysInPlace = false): void {
        this.Change(state => SelectTab(state, id), staysInPlace);
    }

    /** Selects the tab whose page the user clicked in or moved the focus into. The window stays in place. */
    public Use(id: number): void {
        this._store.setState(state => UseTab(state, id));
    }

    /** Selects the open tab at the place, counted from 0, or does nothing when fewer are open. */
    public SelectAt(place: number): void {
        this._store.setState(state => SelectTabAt(state, place));
    }

    /** Selects the open tab after the selected one, and after the last one the first. */
    public SelectNext(): void {
        this._store.setState(SelectNextTab);
    }

    /** Selects the open tab before the selected one, and before the first one the last. */
    public SelectPrevious(): void {
        this._store.setState(SelectPreviousTab);
    }

    /** Closes the tab of the number, by default the selected one, which can come back for ClosedTabMilliseconds. */
    public Close(id = this._store.getState().SelectedId, staysInPlace = false): void {
        this.Change(state => CloseTab(state, id), staysInPlace);
        this._timers.Start(id, ClosedTabMilliseconds, () => {
            this._store.setState(state => ForgetTab(state, id));
        });
    }

    /** Brings back the closed tab of the number, by default the one closed last. */
    public Restore(id = this._store.getState().ClosedIds.at(-1), staysInPlace = false): void {
        if (id !== undefined) {
            this._timers.Stop(id);
            this.Change(state => RestoreTab(state, id), staysInPlace);
        }
    }

    /** Moves the tab of the number to the place among the tabs of the strip, counted from 0. */
    public Move(id: number, place: number): void {
        this._store.setState(state => MoveTab(state, id, place));
    }

    /**
     * Moves the tab of the number by the places in the strip to the right, below 0 for the left, or does nothing when
     * the strip ends before.
     */
    public MoveBy(id: number, places: number): void {
        this._store.setState(state => MoveTabBy(state, id, places));
    }

    /**
     * Docks the tab of the number at the edge of the window, outside the tabs that are docked there already. The page
     * in use stays in use. A new tab opens in the middle when no other tab is left there.
     */
    public Dock(id: number, edge: Edge): void {
        this._store.setState(state => DockTab(state, id, edge));
    }

    /**
     * Brings the docked tab of the number back to the middle and selects it, so that its page shows there. The window
     * stays in place.
     */
    public Undock(id: number): void {
        this.Change(state => UndockTab(state, id), true);
    }

    /**
     * Selects the tab that the user drops on the pages, because the press of a finger that then drags a tab does not,
     * and docks it or brings it back to the middle as the target says. The window stays in place.
     */
    public Drop(target: IDropTarget): void {
        this.Change(state => DropTab(SelectTab(state, target.TabId), target), true);
    }

    /** Makes the change to the sizes in the arrangement of the pages that show, as OpenArrangement gives it. */
    public ChangePageSizes(change: ArrangementChange): void {
        this._store.setState(state => ChangePageSizes(state, change));
    }

    /** Puts the text into the search box of the tab of the number. */
    public SearchIn(id: number, text: string): void {
        this._store.setState(state => SearchIn(state, id, text));
    }

    /** Opens the page in the tab of the number, in the place of the present page and its history. */
    public OpenPage(id: number, page: PageName): void {
        this._store.setState(state => OpenPage(state, id, page));
    }

    /** Changes the history of the page in the tab of the number. */
    public ChangeHistory(id: number, change: HistoryChange): void {
        this._store.setState(state => ChangeHistory(state, id, change));
    }

    /**
     * Changes the arrangement of the page in the tab of the number. The page then opens with it in other tabs, unless
     * the change is a passing one of a drag that goes on.
     */
    public ChangeArrangement(id: number, change: ArrangementChange, isPassing = false): void {
        this._store.setState(state => ChangeArrangement(state, id, change, isPassing));
    }

    /** Makes the change, which can select a tab, and leaves the window where it is when that stays in place. */
    private Change(change: TabChange, staysInPlace: boolean): void {
        this._store.setState(staysInPlace ? InPlace(change) : change);
    }
}