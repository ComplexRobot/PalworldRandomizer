import { type ReactNode, useLayoutEffect, useRef, useState } from "react";
import { GameIcon } from "../Icons/GameIcon.tsx";
import type { IIconPictures } from "../Icons/IIconPictures.ts";
import type { IVisibleParts } from "../Shared/IVisibleParts.ts";
import { ElementMarks } from "./ElementMarks.tsx";
import type { IListedElement } from "./IListedElement.ts";

/** What the pictures of a character show. */
interface IMemberIconProperties {
    /** The name of the icon, or null when the character has none. */
    readonly Name: string | null;

    /** The name of the symbol that marks the character, or null for none. */
    readonly MarkName: string | null;

    /** The word for this mark. */
    readonly MarkWord: string;

    /** The element types of the character. */
    readonly Elements: readonly IListedElement[];

    /** The pictures of the icons. */
    readonly Icons: IIconPictures;

    /** Tells whether the tile is near the view. */
    readonly Visible: IVisibleParts;
}

/**
 * The icon of a character, or something plain of the same size when it has none or the app cannot read it, the symbol
 * that marks the character in the corner of its tile, and those of its element types over the icon. All show only
 * while the tile is near the view, because a list holds hundreds of them. The place of the tile in the list tells this,
 * because the browser does not lay out the parts of a tile further away.
 */
export function MemberIcon(properties: IMemberIconProperties): ReactNode {
    const { Name: name, MarkName: markName, Icons: icons, Visible: visible } = properties;
    const place = useRef<HTMLSpanElement>(null);
    const [isNear, setIsNear] = useState(false);
    useLayoutEffect(() => {
        const tile = place.current?.closest("li") ?? null;
        return tile === null ? undefined : visible.Follow(tile, setIsNear);
    }, [visible]);
    const standIn = <span className="missing-icon" />;
    return <>
        {isNear && markName !== null && <span className="alpha-mark" title={properties.MarkWord}>
            <GameIcon Icons={icons} Name={markName}>{null}</GameIcon>
        </span>}
        <span className="member-icon" ref={place}>
            {name === null ? standIn : isNear && <GameIcon Icons={icons} Name={name}>{standIn}</GameIcon>}
        </span>
        {isNear && <ElementMarks Elements={properties.Elements} Icons={icons} />}
    </>;
}