import { type PointerEvent, useState } from "react";
import type { IPopUpRow } from "../PopUps/IPopUpRow.ts";
import type { Texts } from "../Texts/Texts.ts";
import type { Arrangement } from "./Arrangement.ts";
import type { ArrangementChange } from "./ArrangementChange.ts";
import { PlaceBesideBorders } from "./BorderSpace.ts";
import type { IAreaSize } from "./IAreaSize.ts";
import type { IDockedPart } from "./IDockedPart.ts";
import type { IDockPlace } from "./IDockPlace.ts";
import type { IPlace } from "./IPlace.ts";
import { MoveRows } from "./MoveRows.ts";
import { MovePart } from "./MoveRules.ts";
import { DragPanel } from "./PanelDrag.ts";
import { FittedTo } from "./SmallArea.ts";

/** The area of docked parts whose panels the user moves. */
interface IPanelArea {
    /** The arrangement, which holds each of the parts. */
    readonly Arrangement: Arrangement;

    /** The parts, whose titles name the places beside them. */
    readonly Parts: readonly IDockedPart[];

    /** The names of the panels among the parts. */
    readonly Panels: readonly string[];

    /** The size of the area, or null while it is unknown. */
    readonly Size: IAreaSize | null;

    /** The texts of the UI. */
    readonly Texts: Texts;

    /** Makes the change to the arrangement. */
    readonly OnChange: (change: ArrangementChange) => void;

    /** Leaves the panel open over the main part of an area that is too small, or none for null. */
    readonly OnCover: (panel: string | null) => void;
}

/** The panel that the user drags. */
interface IDraggedPanel {
    /** The name of the panel. */
    readonly Name: string;

    /** The place to which a release would move it. */
    readonly Place: IDockPlace;
}

/** What the area calls and shows so that the user can move its panels. */
interface IPanelMoves {
    /** The place that the dragged panel or its strip gets on a release, or null while a release would move none. */
    readonly DropPlace: IPlace | null;

    /** The rows of the menu that moves the panel. */
    readonly RowsFor: (panel: string) => readonly IPopUpRow[];

    /** Takes each press and each move of a pointer on the header of the panel, and lets a press become a drag. */
    readonly Press: (panel: string, event: PointerEvent<HTMLElement>) => void;
}

/**
 * Moves the panels of the area by a drag or by a menu. An area that is too small after a move shows its panels as
 * strips. A dragged panel then goes to its strip, which stands where the highlighted area was. A panel that the menu
 * moved stays open over the main part, so that the button of the menu keeps the focus.
 */
export function usePanelMoves(area: IPanelArea): IPanelMoves {
    const { Arrangement: arrangement, OnChange: onChange, OnCover: onCover } = area;
    const [dragged, setDragged] = useState<IDraggedPanel | null>(null);

    /** Moves the panel to the place, unless it stands there already. */
    function Move(panel: string, place: IDockPlace): void {
        if (MovePart(arrangement, panel, place) !== arrangement) {
            onChange(before => MovePart(before, panel, place));
        }
    }

    /** The place of the panel, or of its strip, once it stands at the place where the user drags it. */
    function PlaceAfter({ Name: name, Place: place }: IDraggedPanel): IPlace {
        return PlaceBesideBorders(FittedTo(area.Size, MovePart(arrangement, name, place), area.Panels), name);
    }

    return {
        DropPlace: dragged === null ? null : PlaceAfter(dragged),
        RowsFor: panel => MoveRows(arrangement, panel, area.Parts, area.Texts, place => {
            Move(panel, place);
            onCover(panel);
        }),

        /** Shows where the panel would go during the drag, and moves it there on the release. */
        Press(panel, event) {
            DragPanel(event, panel, arrangement, place => {
                setDragged(place === null ? null : { Name: panel, Place: place });
            }, place => {
                Move(panel, place);
                onCover(null);
            });
        },
    };
}