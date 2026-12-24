import type { KeyboardEvent, MouseEvent, PointerEventHandler, ReactNode } from "react";
import { PageAreaId } from "../Pages/PageAreaId.ts";
import { MiddleButton } from "../Shared/MouseButtons.ts";
import { PressButton } from "../Shared/PressButton.tsx";
import { type SymbolName, SymbolText } from "../Shared/SymbolText.tsx";
import { StripEntry } from "./StripEntry.tsx";
import { TabSelector } from "./TabElementId.ts";
import { CloseKey, FocusedPlace } from "./TabKeys.ts";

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

    /** Selects the tab. */
    readonly OnSelect: () => void;

    /** Closes the tab. */
    readonly OnClose: () => void;

    /** Takes each press of a pointer on the tab, but not on its close button. */
    readonly onPointerDown: PointerEventHandler<HTMLElement>;

    /** Takes the entry of the tab when it leaves the strip while one of its controls shows the keyboard focus. */
    readonly OnFocusedLeave: (entry: Element) => void;
}

/** The tabs of the strip that holds the tab, in their order. */
function TabsBeside(tab: HTMLElement): readonly HTMLElement[] {
    return Array.from(tab.closest("[role=tablist]")?.querySelectorAll<HTMLElement>(TabSelector) ?? []);
}

/** Moves the focus from the tab to another one or closes the tab, as the key without a modifier key asks. */
function OnTabKey(event: KeyboardEvent<HTMLElement>, close: () => void): void {
    if (event.ctrlKey || event.shiftKey || event.altKey || event.metaKey) {
        return;
    }

    const tabs = TabsBeside(event.currentTarget);
    const place = FocusedPlace(event.key, tabs.indexOf(event.currentTarget), tabs.length);

    if (place !== null) {
        event.preventDefault();
        tabs[place]?.focus();
    } else if (event.key === CloseKey && !event.repeat) {
        event.preventDefault();
        close();
    }
}

/**
 * The handler of the entry of the tab that closes the tab when the middle mouse button goes down on the entry and comes
 * up there. The event auxclick says the same, but Safari has it only since version 18.2.
 */
function MiddlePressHandler(close: () => void): (event: MouseEvent<HTMLElement>) => void {
    return event => {
        const entry = event.currentTarget;

        if (event.button === MiddleButton) {
            document.addEventListener("mouseup", ({ button, target }) => {
                if (button === MiddleButton && target instanceof Node && entry.contains(target)) {
                    close();
                }
            }, { once: true });
        }
    };
}

/**
 * An open tab with its close button, which lies beside the tab, since ARIA allows a tab no controls inside it. The Tab
 * key reaches the close button of the selected tab alone, and the key Delete closes each tab.
 */
export function Tab(properties: ITabProperties): ReactNode {
    const tabIndex = properties.IsSelected ? 0 : -1;
    return <StripEntry IsSelected={properties.IsSelected} OnFocusedLeave={properties.OnFocusedLeave}
        onMouseDown={MiddlePressHandler(properties.OnClose)}>
        <PressButton id={properties.ElementId} role="tab" className="tab" aria-controls={PageAreaId}
            aria-selected={properties.IsSelected} tabIndex={tabIndex}
            OnPress={properties.OnSelect}
            onPointerDown={properties.onPointerDown}
            onKeyDown={event => {
                OnTabKey(event, properties.OnClose);
            }}>
            <SymbolText Name={properties.Symbol} />
            <span className="tab-title">{properties.Title}</span>
        </PressButton>
        <PressButton id={properties.CloseId} className="close-tab" aria-label={properties.CloseName} tabIndex={tabIndex}
            OnPress={properties.OnClose}>
            <SymbolText Name="Dismiss" IsSmall />
        </PressButton>
    </StripEntry>;
}