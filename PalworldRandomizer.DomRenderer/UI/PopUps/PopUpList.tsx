import { type ReactNode, useRef } from "react";
import type { IPopUpRow } from "./IPopUpRow.ts";
import { OpeningPlace, RowButtons } from "./PopUpKeys.ts";
import { PopUpRows } from "./PopUpRows.tsx";

/** What a pop-up list shows. */
interface IPopUpListProperties {
    /** The button that opens the list, with the attributes and handlers of OpensOnClick or OpensOnRightClick. */
    readonly children: ReactNode;

    /** The id of the list, by which its button names it. */
    readonly Id: string;

    /** The accessible name of the list. */
    readonly Name: string;

    /** The edge of the button that the list lines up with. */
    readonly Alignment: "Left" | "Right";

    /** The rows in their order. */
    readonly Rows: readonly IPopUpRow[];
}

/** The state of a popover that opened. */
const _openState = "open";

/**
 * Gives the list the distances from the left, the top and the right edge of the window to the left, the bottom and the
 * right edge of the button before it, from which its style sheet places it in a web view without position-area.
 */
function MeasureButton(list: HTMLElement): void {
    const button = list.previousElementSibling?.getBoundingClientRect();

    if (button !== undefined) {
        list.style.setProperty("--button-left", `${String(button.left)}px`);
        list.style.setProperty("--button-bottom", `${String(button.bottom)}px`);
        list.style.setProperty("--button-right", `${String(window.innerWidth - button.right)}px`);
    }
}

/**
 * A button and the list that it opens below itself. The browser closes the list on Escape and on a click outside it and
 * gives the focus back to the button when the list closes with the focus in it. The list opens with the focus on the
 * current choice, or on its first row when it marks none. An open list also closes when the focus goes elsewhere in the
 * page, as a shortcut to another tab moves it. The page holds no list without rows, so that an open list closes when it
 * loses its last row.
 */
export function PopUpList(properties: IPopUpListProperties): ReactNode {
    const { Rows: rows } = properties;
    const [firstRow] = rows;
    const list = useRef<HTMLDivElement>(null);
    return <div className="pop-up-place" role="presentation" onBlur={event => {
        if (event.relatedTarget !== null && !event.currentTarget.contains(event.relatedTarget)) {
            list.current?.hidePopover();
        }
    }}>
        {properties.children}
        {firstRow !== undefined && <PopUpRows id={properties.Id} popover="auto"
            aria-label={properties.Name} data-alignment={properties.Alignment} ref={list} Rows={rows}
            OnClose={() => {
                list.current?.hidePopover();
            }}
            onBeforeToggle={event => {
                MeasureButton(event.currentTarget);
            }}
            onToggle={event => {
                if (event.newState === _openState) {
                    RowButtons(event.currentTarget)[OpeningPlace(rows)]?.focus();
                }
            }} />}
    </div>;
}