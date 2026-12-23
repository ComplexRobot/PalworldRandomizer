import type { DOMAttributes, KeyboardEvent, PointerEventHandler, ReactNode } from "react";
import { PageAreaId } from "../Pages/PageAreaId.ts";
import { PressButton } from "../Shared/PressButton.tsx";
import { type SymbolName, SymbolText } from "../Shared/SymbolText.tsx";
import { StripEntry } from "./StripEntry.tsx";
import { CloseKey, FocusedPlace } from "./TabKeys.ts";

/** What a tab shows and does. */
interface ITabProperties {
    /** The id of the element of the tab. */
    readonly ElementId: string;

    /** The title of the tab. */
    readonly Title: string;

    /** The name of the symbol of the tab. */
    readonly Symbol: SymbolName;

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

/** The value of button of a mouse event for the middle button. */
const _middleButton = 1;

/** The tabs of the strip that holds the tab, in their order. */
function TabsBeside(tab: HTMLElement): readonly HTMLElement[] {
    return Array.from(tab.closest("[role=tablist]")?.querySelectorAll<HTMLElement>("[role=tab]") ?? []);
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

/** The handler that closes the tab on the release of the middle mouse button. */
function MiddleClickHandler(close: () => void): Pick<DOMAttributes<HTMLElement>, "onMouseUp"> {
    return {
        onMouseUp: event => {
            if (event.button === _middleButton) {
                close();
            }
        },
    };
}

/** An open tab with its close button, which lies beside the tab, since WebKit gives a tab no controls inside it. */
export function Tab(properties: ITabProperties): ReactNode {
    const middleClick = MiddleClickHandler(properties.OnClose);
    return <StripEntry IsSelected={properties.IsSelected} OnFocusedLeave={properties.OnFocusedLeave}>
        <PressButton id={properties.ElementId} role="tab" className="tab" aria-controls={PageAreaId}
            aria-selected={properties.IsSelected} tabIndex={properties.IsSelected ? 0 : -1}
            OnPress={properties.OnSelect} {...middleClick}
            onPointerDown={properties.onPointerDown}
            onKeyDown={event => {
                OnTabKey(event, properties.OnClose);
            }}>
            <SymbolText Name={properties.Symbol} />
            <span className="tab-title">{properties.Title}</span>
        </PressButton>
        <PressButton className="close-tab" aria-label={properties.CloseName} OnPress={properties.OnClose}
            {...middleClick}>
            <SymbolText Name="Dismiss" />
        </PressButton>
    </StripEntry>;
}