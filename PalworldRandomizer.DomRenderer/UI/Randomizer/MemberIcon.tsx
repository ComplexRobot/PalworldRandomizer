import { type ReactNode, useLayoutEffect, useRef, useState } from "react";
import { GameIcon } from "../Icons/GameIcon.tsx";
import type { IIconPictures } from "../Icons/IIconPictures.ts";
import type { VisibleParts } from "../Shared/VisibleParts.ts";

/** What the icon of a character shows. */
interface IMemberIconProperties {
    /** The name of the icon, or null when the character has none. */
    readonly Name: string | null;

    /** The pictures of the icons. */
    readonly Icons: IIconPictures;

    /** Tells whether the icon is in view. */
    readonly Visible: VisibleParts;
}

/**
 * The icon of a character, or something plain of the same size when it has none or the app cannot read it. The app
 * reads it only while its place is in view, because a list holds hundreds of them.
 */
export function MemberIcon(properties: IMemberIconProperties): ReactNode {
    const { Name: name, Visible: visible } = properties;
    const place = useRef<HTMLSpanElement>(null);
    const [isInView, setIsInView] = useState(false);
    useLayoutEffect(() => place.current === null ? undefined : visible.Follow(place.current, setIsInView), [visible]);
    const standIn = <span className="missing-icon" />;
    return <span className="member-icon" ref={place}>
        {name === null ? standIn : isInView && <GameIcon Icons={properties.Icons} Name={name}>{standIn}</GameIcon>}
    </span>;
}