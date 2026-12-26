import { type ReactNode, useEffect, useLayoutEffect, useRef, useState } from "react";
import type { IPoint } from "../Shared/IPoint.ts";
import { KeepFocus } from "../Shared/KeepFocus.ts";
import { WatchWindow } from "../Shared/WatchWindow.ts";
import type { IPopUpRow } from "./IPopUpRow.ts";
import { PopUpRows, RowButtons } from "./PopUpRows.tsx";

/** What a context menu shows and does. */
interface IContextMenuProperties {
    /** The accessible name of the menu. */
    readonly Name: string;

    /** The point of the window at which the menu opens. */
    readonly Point: IPoint;

    /** The element that the menu belongs to, which stays lit while the menu is open, or null for none. */
    readonly Owner: Element | null;

    /** The rows in their order. */
    readonly Rows: readonly IPopUpRow[];

    /** Takes the menu out of the page. */
    readonly OnClose: () => void;
}

/** The attribute that lights an element in the style sheets while its context menu is open. */
const _litAttribute = "data-menu-open";

/** The state of a popover that closes. */
const _closedState = "closed";

/** The key that closes the menu. */
const _closeKey = "Escape";

/** The events of a mouse press and of an arriving focus. */
const _outsideEvents = ["mousedown", "focusin"] as const;

/** Lights the element until the returned call. */
function Light(owner: Element | null): () => void {
    owner?.toggleAttribute(_litAttribute, true);
    return () => {
        owner?.toggleAttribute(_litAttribute, false);
    };
}

/** Calls act when a mouse button is pressed or the focus arrives outside the element, until the returned call. */
function WatchOutside(element: Element | null, act: () => void): () => void {
    return WatchWindow(_outsideEvents, event => {
        if (event.target instanceof Node && element?.contains(event.target) !== true) {
            act();
        }
    });
}

/**
 * The element that gets the focus back after the menu: the focused one, or the button of the pop-up list that holds it,
 * because an open list closes when the menu takes the focus.
 */
function FocusBefore(): Element | null {
    const focused = document.activeElement;
    return focused?.closest(".pop-up")?.previousElementSibling ?? focused;
}

/**
 * Gives the focus back to the element that had it before the menu, unless it left the menu already. The element shows
 * it after a menu that the keyboard opened.
 */
function GiveFocusBack(menu: Element | null, last: Element | null, isByKeyboard: boolean): void {
    if (last instanceof HTMLElement && menu?.contains(document.activeElement) === true) {
        last.focus(isByKeyboard ? { preventScroll: true, focusVisible: true } : { preventScroll: true });
    }
}

/** The distance, below 0 or none, by which the menu moves so that it ends inside the window of the size. */
function DistanceInto(size: "100vw" | "100dvh", start: number): string {
    return `min(0px, ${size} - ${String(start)}px - 100%)`;
}

/**
 * A context menu, which is open as long as the page holds it. A popover that the browser closes by itself would close
 * at the release of the right button, because Linux and macOS open a context menu at the press. So the menu itself
 * closes on a press outside it, on Escape, before a pick acts and when a call hides its popover, and gives the focus
 * back. It also closes when the focus goes elsewhere in the page, and leaves it there. It marks its first row only when
 * its owner had the focus, as after the menu key. No event tells the key from the mouse in every browser. Whoever opens
 * the menu therefore has to take the focus from the owner at a press of the mouse.
 */
export function ContextMenu(properties: IContextMenuProperties): ReactNode {
    const { Point: point, Owner: owner, OnClose: onClose } = properties;
    const menu = useRef<HTMLDivElement>(null);
    const [lastFocused] = useState(FocusBefore);
    const [marksFirstRow] = useState(owner?.contains(lastFocused) === true);

    /** Gives the focus back and closes the menu. */
    function Close(): void {
        GiveFocusBack(menu.current, lastFocused, marksFirstRow);
        onClose();
    }

    useLayoutEffect(() => {
        menu.current?.togglePopover();
        (marksFirstRow ? RowButtons(menu.current)[0] : menu.current)?.focus();
    }, [marksFirstRow]);
    useLayoutEffect(() => Light(owner), [owner]);
    useEffect(() => WatchOutside(menu.current, Close));
    return <PopUpRows popover="manual" aria-label={properties.Name} ref={menu} Rows={properties.Rows} OnClose={Close}
        tabIndex={-1}
        style={{
            left: point.Left,
            top: point.Top,
            translate: `${DistanceInto("100vw", point.Left)} ${DistanceInto("100dvh", point.Top)}`,
        }}
        onBeforeToggle={event => {
            if (event.newState === _closedState) {
                Close();
            }
        }}
        onMouseDown={KeepFocus}
        onContextMenu={event => {
            event.preventDefault();
        }}
        onKeyDown={event => {
            if (event.key === _closeKey) {
                event.preventDefault();
                Close();
            }
        }} />;
}