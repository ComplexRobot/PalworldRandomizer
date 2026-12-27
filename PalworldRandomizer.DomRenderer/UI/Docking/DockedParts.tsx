import { type ReactNode, useRef, useState } from "react";
import { TextOf, type Texts } from "../Texts/Texts.ts";
import { useAreaSize } from "./AreaSize.tsx";
import type { Arrangement } from "./Arrangement.ts";
import type { ArrangementChange } from "./ArrangementChange.ts";
import { SetHidden } from "./ArrangementRules.ts";
import { PlaceBesideBorders } from "./BorderSpace.ts";
import { DockedBorders } from "./DockedBorders.tsx";
import { DockedPanel } from "./DockedPanel.tsx";
import { DropArea } from "./DropArea.tsx";
import type { IDockedPart } from "./IDockedPart.ts";
import type { IPlace } from "./IPlace.ts";
import { usePanelMoves } from "./PanelMoves.tsx";
import { PartPlace } from "./PartPlaces.ts";
import { PlaceStyle } from "./PlaceStyle.ts";
import { FittedTo, InPlaceOfMain, IsTooSmall } from "./SmallArea.ts";

/** What an area of docked parts shows and does. */
interface IDockedPartsProperties {
    /** The arrangement, which holds each of the parts. */
    readonly Arrangement: Arrangement;

    /** The parts in the order in which the keyboard and a screen reader reach them. */
    readonly Parts: readonly IDockedPart[];

    /** What the main part shows. Once it is another object, the main part comes back from under a panel. */
    readonly MainSubject?: object;

    /** The texts of the UI. */
    readonly Texts: Texts;

    /** Makes the change to the arrangement. */
    readonly OnChange: (change: ArrangementChange) => void;
}

/**
 * The panel that covers the main part of a small area, null while none does, and what changes it. The main part comes
 * back once the area is no longer small or the main part shows another object.
 */
function useCovering(isSmall: boolean, mainSubject?: object): readonly [string | null, (panel: string | null) => void] {
    const [covering, setCovering] = useState<string | null>(null);
    const [subject, setSubject] = useState(mainSubject);

    if (!isSmall && covering !== null) {
        setCovering(null);
    }

    if (subject !== mainSubject) {
        setSubject(mainSubject);
        setCovering(null);
    }

    return [covering, setCovering];
}

/**
 * Parts that fill the element around them as their arrangement says. All parts lie side by side in the document, in an
 * order that no change of the arrangement touches, because a part whose element moves in the document loses its scroll
 * position. While the area is too small for all parts, it shows the panels as strips and leaves the arrangement as it
 * is. A panel that the user opens then covers the main part until the user hides or drags it, the area grows or the
 * main part shows something else. Between open neighbors lie borders that change their sizes, and no part shows smaller
 * than its least size. During the drag of a panel, a highlighted area shows the place that the panel gets.
 */
export function DockedParts(properties: IDockedPartsProperties): ReactNode {
    const { Arrangement: arrangement, Parts: parts, MainSubject: mainSubject, Texts: texts } = properties;
    const { OnChange: onChange } = properties;
    const area = useRef<HTMLDivElement>(null);
    const size = useAreaSize(area);
    const isSmall = size !== null && IsTooSmall(size, arrangement);
    const [covering, setCovering] = useCovering(isSmall, mainSubject);
    const panels = parts.filter(part => part.Title !== null).map(part => part.Name);
    const closed = FittedTo(size, arrangement, panels);
    const shown = covering === null ? closed : InPlaceOfMain(closed, panels, covering);
    const main = parts.find(part => part.Title === null)?.Name;
    const { DropPlace: dropPlace, RowsFor: rowsFor, Press: press } = usePanelMoves({
        Arrangement: arrangement, Parts: parts, Panels: panels, Size: size, Texts: texts, OnChange: onChange,
        OnCover: setCovering,
    });

    /** The place of the panel once it is open. */
    function OpenPlaceOf(panel: string): IPlace {
        const open = isSmall ? InPlaceOfMain(closed, panels, panel)
            : FittedTo(size, SetHidden(arrangement, panel, false), panels);
        return PlaceBesideBorders(open, panel);
    }

    /** Hides the panel or opens it again, in a small area only for as long as the area is small. */
    function Hide(panel: string, isHidden: boolean): void {
        if (isSmall) {
            setCovering(isHidden ? null : panel);
        } else {
            onChange(before => SetHidden(before, panel, isHidden));
        }
    }

    return <div className="docked-parts" ref={area}>
        {parts.map(({ Name: name, Title: title, Content: content }) => title === null
            ? <div key={name} className="docked-part" data-part={covering === null ? name : undefined}
                style={PlaceStyle(PlaceBesideBorders(closed, name), covering === null)}>
                {content}
            </div>
            : <DockedPanel key={name} Title={title} Place={PartPlace(shown, name)} Texts={texts}
                StandsFor={covering === name ? main : name} Rows={rowsFor(name)} OpenPlace={OpenPlaceOf(name)}
                OnPress={event => {
                    press(name, event);
                }}
                OnHide={isHidden => {
                    Hide(name, isHidden);
                }}>
                {content}
            </DockedPanel>)}
        {dropPlace !== null && <DropArea Place={dropPlace} />}
        {size !== null && <DockedBorders Arrangement={arrangement} Shown={shown} Size={size} OnChange={onChange}
            NameOf={name => parts.find(part => part.Name === name)?.Title ?? TextOf(texts, "MainPartName")} />}
    </div>;
}