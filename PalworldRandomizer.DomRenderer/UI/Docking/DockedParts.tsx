import type { ReactNode } from "react";
import type { Texts } from "../Texts/Texts.ts";
import type { Arrangement } from "./Arrangement.ts";
import type { ArrangementChange } from "./ArrangementChange.ts";
import { DockedPanel } from "./DockedPanel.tsx";
import type { IDockedPart } from "./IDockedPart.ts";
import { PartPlace } from "./PartPlaces.ts";
import { PlaceStyle } from "./PlaceStyle.ts";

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
 * position.
 */
export function DockedParts(properties: IDockedPartsProperties): ReactNode {
    const { Arrangement: arrangement, Texts: texts, OnChange: onChange } = properties;
    return <div className="docked-parts">
        {properties.Parts.map(({ Name: name, Title: title, Content: content }) => title === null
            ? <div key={name} className="docked-part" data-part={name}
                style={PlaceStyle(PartPlace(arrangement, name).Place, true)}>
                {content}
            </div>
            : <DockedPanel key={name} Name={name} Title={title} Arrangement={arrangement} Parts={properties.Parts}
                Texts={texts} OnChange={onChange}>
                {content}
            </DockedPanel>)}
    </div>;
}