import { type HTMLAttributes, type ReactNode, useRef } from "react";
import { SymbolText } from "../Shared/SymbolText.tsx";
import type { IPopUpRow } from "./IPopUpRow.ts";
import { RowAfterKey } from "./PopUpKeys.ts";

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

/** The place of the row that has the focus when the list opens. */
const _firstPlace = 0;

/** Moves the focus to the row at the place in the list. */
function FocusRow(list: Element, place: number): void {
    list.querySelectorAll<HTMLElement>(":scope > button")[place]?.focus();
}

/** The role of the row, that of a choice in a list that marks one. */
function RowRole(row: IPopUpRow): Pick<HTMLAttributes<HTMLElement>, "role" | "aria-checked"> {
    return row.IsCurrent === undefined
        ? { role: "menuitem" } : { role: "menuitemradio", "aria-checked": row.IsCurrent };
}

/**
 * A button and the list that it opens below itself, a menu in a popover of the browser. The browser shows the list
 * above the page, closes it on Escape and on a click outside it and gives the focus back to the button when the list
 * closes with the focus in it. The list opens with the focus on its first row, and a pick closes it and then acts. The
 * page holds no list without rows, so that an open list closes when it loses its last row.
 */
export function PopUpList(properties: IPopUpListProperties): ReactNode {
    const { Rows: rows } = properties;
    const [firstRow] = rows;
    const list = useRef<HTMLDivElement>(null);
    return <div className="pop-up-place">
        {properties.children}
        {firstRow !== undefined && <div id={properties.Id} className="pop-up" popover="auto" role="menu"
            aria-label={properties.Name} data-alignment={properties.Alignment} ref={list} onToggle={event => {
                if (event.newState === _openState) {
                    FocusRow(event.currentTarget, _firstPlace);
                }
            }}>
            {rows.map((row, place) => <button key={row.Key} type="button" className="pop-up-row" {...RowRole(row)}
                onClick={() => {
                    list.current?.hidePopover();
                    row.OnPick();
                }}
                onKeyDown={event => {
                    const next = RowAfterKey(event, place, rows.length);

                    if (next !== null && list.current !== null) {
                        event.preventDefault();
                        FocusRow(list.current, next);
                    }
                }}>
                {row.IsCurrent !== undefined && <span className="pop-up-mark"><SymbolText Name="Checkmark" /></span>}
                {row.Content}
            </button>)}
        </div>}
    </div>;
}