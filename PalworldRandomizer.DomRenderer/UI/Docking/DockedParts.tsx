import { type ReactNode, useRef, useState } from "react";
import type { Texts } from "../Texts/Texts.ts";
import { useAreaSize } from "./AreaSize.tsx";
import type { Arrangement } from "./Arrangement.ts";
import type { ArrangementChange } from "./ArrangementChange.ts";
import { SetHidden } from "./ArrangementRules.ts";
import { DockedPanel } from "./DockedPanel.tsx";
import type { IDockedPart } from "./IDockedPart.ts";
import { OpenPlace, PartPlace } from "./PartPlaces.ts";
import { PlaceStyle } from "./PlaceStyle.ts";
import { InPlaceOfMain, IsTooSmall, WithHiddenPanels } from "./SmallArea.ts";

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
 * Parts that fill the element around them as their arrangement says. All parts lie side by side in the document, in an
 * order that no change of the arrangement touches, because a part whose element moves in the document loses its scroll
 * position. While the area is too small for all parts, it shows the panels as strips and leaves the arrangement as it
 * is. A panel that the user opens then covers the main part until the user hides it, the area grows or the main part
 * shows something else.
 */
export function DockedParts(properties: IDockedPartsProperties): ReactNode {
    const { Arrangement: arrangement, Parts: parts, MainSubject: mainSubject, OnChange: onChange } = properties;
    const area = useRef<HTMLDivElement>(null);
    const size = useAreaSize(area);
    const [covering, setCovering] = useState<string | null>(null);
    const [subject, setSubject] = useState(mainSubject);
    const isSmall = size !== null && IsTooSmall(size, arrangement);
    const panels = parts.filter(part => part.Title !== null).map(part => part.Name);
    const closed = isSmall ? WithHiddenPanels(arrangement, panels) : arrangement;
    const shown = covering === null ? closed : InPlaceOfMain(closed, panels, covering);

    if (!isSmall && covering !== null) {
        setCovering(null);
    }

    if (subject !== mainSubject) {
        setSubject(mainSubject);
        setCovering(null);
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
                style={PlaceStyle(PartPlace(closed, name).Place, covering === null)}>
                {content}
            </div>
            : <DockedPanel key={name} Title={title} Place={PartPlace(shown, name)} Texts={properties.Texts}
                OpenPlace={isSmall ? PartPlace(InPlaceOfMain(closed, panels, name), name).Place
                    : OpenPlace(arrangement, name)}
                OnHide={isHidden => {
                    Hide(name, isHidden);
                }}>
                {content}
            </DockedPanel>)}
    </div>;
}