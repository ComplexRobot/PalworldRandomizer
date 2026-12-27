import { type ReactNode, useRef, useState } from "react";
import { TextOf, type Texts } from "../Texts/Texts.ts";
import { useAreaSize } from "./AreaSize.tsx";
import type { Arrangement } from "./Arrangement.ts";
import type { ArrangementChange } from "./ArrangementChange.ts";
import { SetHidden } from "./ArrangementRules.ts";
import { PlaceBesideBorders } from "./BorderSpace.ts";
import { DockedBorders } from "./DockedBorders.tsx";
import { DockedPanel } from "./DockedPanel.tsx";
import { FittedArrangement } from "./FittedArrangement.ts";
import type { IDockedPart } from "./IDockedPart.ts";
import type { IPlace } from "./IPlace.ts";
import { PartPlace } from "./PartPlaces.ts";
import { PlaceStyle } from "./PlaceStyle.ts";
import { InPlaceOfMain, IsTooSmall, WithHiddenPanels } from "./SmallArea.ts";

/** What an area of docked parts shows and does. */
interface IDockedPartsProperties {
    /** The arrangement, which holds each of the parts. */
    readonly Arrangement: Arrangement;

    /** The parts in the order in which the keyboard and a screen reader reach them. */
    readonly Parts: readonly IDockedPart[];

    /** The texts of the UI. */
    readonly Texts: Texts;

    /** Makes the change to the arrangement. */
    readonly OnChange: (change: ArrangementChange) => void;
}

/**
 * Parts that fill the element around them as their arrangement says. All parts lie side by side in the document, in an
 * order that no change of the arrangement touches, because a part whose element moves in the document loses its scroll
 * position. While the area is too small for all parts, it shows the panels as strips and leaves the arrangement as it
 * is. A panel that the user opens then covers the main part until the user hides it or the area grows. Between open
 * neighbors lie borders that change their sizes, and no part shows smaller than its least size.
 */
export function DockedParts(properties: IDockedPartsProperties): ReactNode {
    const { Arrangement: arrangement, Parts: parts, Texts: texts, OnChange: onChange } = properties;
    const area = useRef<HTMLDivElement>(null);
    const size = useAreaSize(area);
    const [covering, setCovering] = useState<string | null>(null);
    const isSmall = size !== null && IsTooSmall(size, arrangement);
    const panels = parts.filter(part => part.Title !== null).map(part => part.Name);
    const closed = FittedArrangement(isSmall ? WithHiddenPanels(arrangement, panels) : arrangement, size);
    const shown = covering === null ? closed : InPlaceOfMain(closed, panels, covering);

    if (!isSmall && covering !== null) {
        setCovering(null);
    }

    /** The place of the panel once it is open. */
    function OpenPlaceOf(panel: string): IPlace {
        const open = isSmall ? InPlaceOfMain(closed, panels, panel)
            : FittedArrangement(SetHidden(arrangement, panel, false), size);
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
            ? <div key={name} className="docked-part"
                style={PlaceStyle(PlaceBesideBorders(closed, name), covering === null)}>
                {content}
            </div>
            : <DockedPanel key={name} Title={title} Place={PartPlace(shown, name)} Texts={texts}
                OpenPlace={OpenPlaceOf(name)}
                OnHide={isHidden => {
                    Hide(name, isHidden);
                }}>
                {content}
            </DockedPanel>)}
        {size !== null && <DockedBorders Arrangement={arrangement} Shown={shown} Size={size} OnChange={onChange}
            NameOf={name => parts.find(part => part.Name === name)?.Title ?? TextOf(texts, "MainPartName")} />}
    </div>;
}