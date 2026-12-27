import type { IPopUpRow } from "../PopUps/IPopUpRow.ts";
import { TextOf, TextWith, type Texts } from "../Texts/Texts.ts";
import type { Arrangement } from "./Arrangement.ts";
import type { IDockedPart } from "./IDockedPart.ts";
import type { IDockPlace } from "./IDockPlace.ts";
import { MovePart, PlacesFor } from "./MoveRules.ts";

/** The text for the place, which names the part at whose side it is. A part without a title is the main one. */
function PlaceText({ Neighbor: neighbor, Edge: edge }: IDockPlace, parts: readonly IDockedPart[],
    texts: Texts): string {
    if (neighbor === null) {
        return TextOf(texts, `${edge}EdgeRowName`);
    }

    const title = parts.find(part => part.Name === neighbor)?.Title ?? TextOf(texts, "MainPartName");
    return TextWith(texts, `${edge}SideRowName`, title);
}

/**
 * The rows of the menu that moves the part of the name in the arrangement, one for each place that it can take. The
 * row of its present place has the check mark, and a line separates the edges from the sides of the other parts.
 */
export function MoveRows(arrangement: Arrangement, name: string, parts: readonly IDockedPart[], texts: Texts,
    move: (place: IDockPlace) => void): readonly IPopUpRow[] {
    const places = PlacesFor(arrangement, name);
    const firstSide = places.find(place => place.Neighbor !== null);
    return places.map((place): IPopUpRow => ({
        Key: `${place.Edge} ${place.Neighbor ?? ""}`,
        Content: PlaceText(place, parts, texts),
        IsCurrent: MovePart(arrangement, name, place) === arrangement,
        StartsGroup: place === firstSide,

        /** Moves the part to the place. */
        OnPick() {
            move(place);
        },
    }));
}