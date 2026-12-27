import { type ComponentProps, Fragment, type HTMLAttributes, type ReactNode } from "react";
import { SymbolText } from "../Shared/SymbolText.tsx";
import type { IPopUpRow } from "./IPopUpRow.ts";
import { RowAfterKey } from "./PopUpKeys.ts";

/** What the popover of a pop-up list shows and does: the attributes of an element of HTML and its rows. */
interface IPopUpRowsProperties extends Omit<ComponentProps<"div">, "children" | "className" | "role"> {
    /** The rows in their order. */
    readonly Rows: readonly IPopUpRow[];

    /** Closes the list before a pick acts. */
    readonly OnClose: () => void;
}

/** The buttons of the rows of the list, in their order. */
export function RowButtons(list: Element | null): readonly HTMLElement[] {
    return Array.from(list?.querySelectorAll<HTMLElement>(":scope > button") ?? []);
}

/** The role of the row, that of a choice in a list that marks one. */
function RowRole(row: IPopUpRow): Pick<HTMLAttributes<HTMLElement>, "role" | "aria-checked"> {
    return row.IsCurrent === undefined
        ? { role: "menuitem" } : { role: "menuitemradio", "aria-checked": row.IsCurrent };
}

/**
 * The rows of a pop-up list, a menu in a popover of the browser, which shows it above the page. A pick closes it and
 * then acts. The keys move the focus from row to row, also to a dimmed one, as in the menus of Windows.
 */
export function PopUpRows(properties: IPopUpRowsProperties): ReactNode {
    const { Rows: rows, OnClose: onClose, onKeyDown, tabIndex, ...attributes } = properties;
    return <div {...attributes} className="raised-box pop-up" role="menu" tabIndex={tabIndex} onKeyDown={event => {
        onKeyDown?.(event);
        const buttons = RowButtons(event.currentTarget);
        const next = RowAfterKey(event, buttons.findIndex(row => row === event.target), buttons.length);

        if (next !== null) {
            event.preventDefault();
            buttons[next]?.focus({ focusVisible: true });
        }
    }}>
        {rows.map(row => <Fragment key={row.Key}>
            {row.StartsGroup === true && <hr className="pop-up-line" />}
            <button type="button" className="pop-up-row" {...RowRole(row)} aria-disabled={row.IsDisabled}
                onClick={() => {
                    if (row.IsDisabled !== true) {
                        onClose();
                        row.OnPick();
                    }
                }}>
                {row.IsCurrent !== undefined && <span className="pop-up-mark"><SymbolText Name="Checkmark" /></span>}
                {row.Content}
                {row.Hint !== undefined && <span className="pop-up-hint">{row.Hint}</span>}
            </button>
        </Fragment>)}
    </div>;
}