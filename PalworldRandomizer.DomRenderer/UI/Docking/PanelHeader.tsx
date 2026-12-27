import type { MouseEvent, PointerEvent, ReactNode, Ref } from "react";
import type { IPopUpRow } from "../PopUps/IPopUpRow.ts";
import { KeepFocus } from "../Shared/KeepFocus.ts";
import { SymbolText } from "../Shared/SymbolText.tsx";
import { TextWith, type Texts } from "../Texts/Texts.ts";
import { MoveMenu } from "./MoveMenu.tsx";

/** What the header of a docked panel shows and does. */
interface IPanelHeaderProperties {
    /** The title of the panel. */
    readonly Title: string;

    /** The id of the element with the title. */
    readonly TitleId: string;

    /** Takes the button that hides the panel. */
    readonly HideButton: Ref<HTMLButtonElement>;

    /** The rows of the menu that moves the panel. */
    readonly Rows: readonly IPopUpRow[];

    /** The texts of the UI. */
    readonly Texts: Texts;

    /** Takes each press and each move of a pointer beside the buttons. A press may become a drag of the panel. */
    readonly OnPress: (event: PointerEvent<HTMLElement>) => void;

    /** Hides the panel after a click on the button for that. */
    readonly OnHide: (event: MouseEvent<HTMLButtonElement>) => void;
}

/** Whether the target of an event lies in the buttons of the header or in their menu. */
function IsOnButtons(target: EventTarget): boolean {
    return target instanceof Element && target.closest(".panel-buttons") !== null;
}

/**
 * The header of a docked panel: its title, the menu of the places to which the panel can move and the button that hides
 * the panel. The user also drags the panel to these places by the header. A press on the header leaves the focus where
 * it is.
 */
export function PanelHeader(properties: IPanelHeaderProperties): ReactNode {
    const { Title: title, Texts: texts, HideButton: hideButton, OnPress: onPress } = properties;

    /** Hands over a press or a move of a pointer beside the buttons. A press can arrive as a move. */
    function Press(event: PointerEvent<HTMLElement>): void {
        if (!IsOnButtons(event.target)) {
            onPress(event);
        }
    }

    return <div className="panel-header" role="presentation" onPointerDown={Press} onPointerMove={Press}
        onMouseDown={event => {
            if (!IsOnButtons(event.target)) {
                KeepFocus(event);
            }
        }}>
        <div className="panel-handle">
            <SymbolText Name="ReOrderDotsVertical" />
            <h2 className="panel-title" id={properties.TitleId}>{title}</h2>
        </div>
        <div className="panel-buttons">
            <MoveMenu Name={TextWith(texts, "MovePanelButtonName", title)} Rows={properties.Rows} />
            <button type="button" className="flat-button" ref={hideButton}
                aria-label={TextWith(texts, "HidePanelButtonName", title)} onClick={properties.OnHide}>
                <SymbolText Name="Subtract" />
            </button>
        </div>
    </div>;
}