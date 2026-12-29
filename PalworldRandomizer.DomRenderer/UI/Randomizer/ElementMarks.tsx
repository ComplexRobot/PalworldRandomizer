import type { ReactNode } from "react";
import { GameIcon } from "../Icons/GameIcon.tsx";
import type { IIconPictures } from "../Icons/IIconPictures.ts";
import { ElementSymbolsOf } from "./ElementTypes.ts";
import type { IListedElement } from "./IListedElement.ts";

/** What the marks of the element types show. */
interface IElementMarksProperties {
    /** The element types, in the order of the game data. */
    readonly Elements: readonly IListedElement[];

    /** The pictures of the icons. */
    readonly Icons: IIconPictures;
}

/**
 * The symbols of the element types of a character, each with its word as the tooltip. They lie over the icon of the
 * character, so that they take no room of their own.
 */
export function ElementMarks({ Elements: elements, Icons: icons }: IElementMarksProperties): ReactNode {
    return <span className="element-marks">
        {ElementSymbolsOf(elements).map(({ Word: word, Icon: icon }) =>
            <span className="element-mark" key={icon} title={word}>
                <GameIcon Icons={icons} Name={icon}>{null}</GameIcon>
            </span>)}
    </span>;
}