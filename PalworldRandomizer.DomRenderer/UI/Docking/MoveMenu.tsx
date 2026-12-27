import { type ReactNode, useId } from "react";
import type { IPopUpRow } from "../PopUps/IPopUpRow.ts";
import { PopUpList } from "../PopUps/PopUpList.tsx";
import { OpensOnClick } from "../PopUps/PopUpOpeners.ts";
import { SymbolText } from "../Shared/SymbolText.tsx";

/** What the menu that moves a panel shows. */
interface IMoveMenuProperties {
    /** The accessible name of the button and of its menu. */
    readonly Name: string;

    /** The rows with the places. */
    readonly Rows: readonly IPopUpRow[];
}

/**
 * The button that opens the menu with the places to which a panel can move. The button has the focus after a pick. The
 * menu may open upward, because a panel can stand at the bottom of the window.
 */
export function MoveMenu(properties: IMoveMenuProperties): ReactNode {
    const { Name: name, Rows: rows } = properties;
    const listId = useId();
    return <PopUpList Id={listId} Name={name} Alignment="Right" MayOpenUpward Rows={rows}>
        <button type="button" className="flat-button" aria-label={name} {...OpensOnClick(listId)}>
            <SymbolText Name="MoreHorizontal" />
        </button>
    </PopUpList>;
}