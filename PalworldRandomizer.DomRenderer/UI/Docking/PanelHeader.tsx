import type { MouseEvent, PointerEvent, ReactNode, Ref } from "react";
import { KeepFocus } from "../Shared/KeepFocus.ts";
import { SymbolText } from "../Shared/SymbolText.tsx";
import { TextWith, type Texts } from "../Texts/Texts.ts";
import type { Arrangement } from "./Arrangement.ts";
import type { ArrangementChange } from "./ArrangementChange.ts";
import type { IDockedPart } from "./IDockedPart.ts";
import type { IDockPlace } from "./IDockPlace.ts";
import { MoveMenu } from "./MoveMenu.tsx";
import { MoveRows } from "./MoveRows.ts";
import { MovePart } from "./MoveRules.ts";
import { DragPanel } from "./PanelDrag.ts";

/** What the header of a docked panel shows and does. */
interface IPanelHeaderProperties {
    /** The name of the panel in the arrangement. */
    readonly Name: string;

    /** The title of the panel. */
    readonly Title: string;

    /** The id of the element with the title. */
    readonly TitleId: string;

    /** Takes the button that hides the panel. */
    readonly HideButton: Ref<HTMLButtonElement>;

    /** The arrangement that holds the panel. */
    readonly Arrangement: Arrangement;

    /** All parts of the arrangement, whose titles name the places beside them. */
    readonly Parts: readonly IDockedPart[];

    /** The texts of the UI. */
    readonly Texts: Texts;

    /** Takes the place to which a release would move the dragged panel, or null for none. */
    readonly OnAim: (place: IDockPlace | null) => void;

    /** Makes the change to the arrangement. */
    readonly OnChange: (change: ArrangementChange) => void;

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
    const {
        Name: name, Title: title, TitleId: titleId, HideButton: hideButton, Arrangement: arrangement, Parts: parts,
        Texts: texts, OnAim: onAim, OnChange: onChange, OnHide: onHide,
    } = properties;

    /** Moves the panel to the place, unless it stands there already. */
    function Move(place: IDockPlace): void {
        if (MovePart(arrangement, name, place) !== arrangement) {
            onChange(before => MovePart(before, name, place));
        }
    }

    /** Lets a press beside the buttons become a drag of the panel. */
    function Press(event: PointerEvent<HTMLElement>): void {
        if (!IsOnButtons(event.target)) {
            DragPanel(event, name, arrangement, onAim, Move);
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
            <h2 className="panel-title" id={titleId}>{title}</h2>
        </div>
        <div className="panel-buttons">
            <MoveMenu Name={TextWith(texts, "MovePanelButtonName", title)}
                Rows={MoveRows(arrangement, name, parts, texts, Move)} />
            <button type="button" className="flat-button" ref={hideButton}
                aria-label={TextWith(texts, "HidePanelButtonName", title)} onClick={onHide}>
                <SymbolText Name="Subtract" />
            </button>
        </div>
    </div>;
}