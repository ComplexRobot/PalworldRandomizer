import { type KeyboardEvent, type MouseEvent, type PointerEventHandler, type ReactNode, useId } from "react";
import type { Edge } from "../Docking/Edge.ts";
import { PageAreaId } from "../Pages/PageAreaId.ts";
import { MiddleButton } from "../Shared/MouseButtons.ts";
import { PressButton } from "../Shared/PressButton.tsx";
import { type SymbolName, SymbolText } from "../Shared/SymbolText.tsx";
import { IsMac } from "../Shared/System.ts";
import { StripEntry } from "./StripEntry.tsx";
import { StripSelector, TabSelector } from "./TabElementId.ts";
import { ClosesTab, FocusedPlace, MovedPlaces, MoveShortcuts } from "./TabKeys.ts";

/** Where a docked tab stands. */
interface IDocked {
    /** The edge of the window at which the page of the tab shows. */
    readonly Edge: Edge;

    /** The text that tells the edge. */
    readonly Text: string;
}

/** What a tab shows and does. */
interface ITabProperties {
    /** The id of the element of the tab. */
    readonly ElementId: string;

    /** The title of the tab. */
    readonly Title: string;

    /** The name of the symbol of the tab. */
    readonly Symbol: SymbolName;

    /** The id of the element of the close button. */
    readonly CloseId: string;

    /** The accessible name of the close button. */
    readonly CloseName: string;

    /** Whether the tab is the selected one. */
    readonly IsSelected: boolean;

    /** Where the tab is docked, or null while it is not. */
    readonly Docked: IDocked | null;

    /** Selects the tab, by a pointer or by the keyboard. */
    readonly OnSelect: (isByPointer: boolean) => void;

    /** Closes the tab, by a pointer or by the keyboard. */
    readonly OnClose: (isByPointer: boolean) => void;

    /** Moves the tab in the strip by the places to the right, below 0 for the left. */
    readonly OnMove: (places: number) => void;

    /** Takes each press and each move of a pointer on the tab, but not on its close button. */
    readonly OnPointer: PointerEventHandler<HTMLElement>;

    /** Takes the entry of the tab when it leaves the strip while one of its controls shows the keyboard focus. */
    readonly OnFocusedLeave: (entry: Element) => void;
}

/** The tabs of the strip that holds the tab, in their order. */
function TabsBeside(tab: HTMLElement): readonly HTMLElement[] {
    return Array.from(tab.closest(StripSelector)?.querySelectorAll<HTMLElement>(TabSelector) ?? []);
}

/** Moves the focus from the tab to another one, moves the tab or closes it, as the key press on the tab asks. */
function OnTabKey(event: KeyboardEvent<HTMLElement>, properties: ITabProperties): void {
    const tabs = TabsBeside(event.currentTarget);
    const place = FocusedPlace(event, tabs.indexOf(event.currentTarget), tabs.length);
    const places = MovedPlaces(event, IsMac());

    if (place !== null) {
        tabs[place]?.focus();
    } else if (places !== null) {
        properties.OnMove(places);
    } else if (ClosesTab(event)) {
        properties.OnClose(false);
    } else {
        return;
    }

    event.preventDefault();
}

/**
 * The handler of the entry of the tab that closes the tab when the middle mouse button goes down on the entry and comes
 * up there. The event auxclick says the same, but Safari has it only since version 18.2. The release is canceled,
 * because browsers on Linux paste the marked text on it, into the search box of the page that then has the focus.
 */
function MiddlePressHandler(close: (isByPointer: boolean) => void): (event: MouseEvent<HTMLElement>) => void {
    return event => {
        const entry = event.currentTarget;

        if (event.button === MiddleButton) {
            document.addEventListener("mouseup", release => {
                if (release.button === MiddleButton && release.target instanceof Node
                    && entry.contains(release.target)) {
                    release.preventDefault();
                    close(true);
                }
            }, { once: true });
        }
    };
}

/**
 * An open tab with its close button, which lies beside the tab, since ARIA allows a tab no controls inside it. The Tab
 * key reaches the close button of the selected tab alone, and the key Delete closes each tab. A screen reader tells the
 * keys that move the tab, and where a docked tab stands, which a mark shows.
 */
export function Tab(properties: ITabProperties): ReactNode {
    const { Docked: docked } = properties;
    const tabIndex = properties.IsSelected ? 0 : -1;
    const dockedTextId = useId();
    return <StripEntry IsSelected={properties.IsSelected} OnFocusedLeave={properties.OnFocusedLeave}
        onMouseDown={MiddlePressHandler(properties.OnClose)}>
        <PressButton id={properties.ElementId} role="tab" className="tab" aria-controls={PageAreaId}
            aria-selected={properties.IsSelected} aria-keyshortcuts={MoveShortcuts(IsMac())} tabIndex={tabIndex}
            aria-describedby={docked === null ? undefined : dockedTextId}
            OnPress={properties.OnSelect}
            onPointerDown={properties.OnPointer}
            onPointerMove={properties.OnPointer}
            onKeyDown={event => {
                OnTabKey(event, properties);
            }}>
            <SymbolText Name={properties.Symbol} />
            {docked !== null && <span className="docked-mark" data-edge={docked.Edge} />}
            <span className="tab-title">{properties.Title}</span>
        </PressButton>
        <PressButton id={properties.CloseId} className="close-tab" aria-label={properties.CloseName} tabIndex={tabIndex}
            OnPress={properties.OnClose}>
            <SymbolText Name="Dismiss" IsSmall />
        </PressButton>
        {docked !== null && <span id={dockedTextId} hidden>{docked.Text}</span>}
    </StripEntry>;
}