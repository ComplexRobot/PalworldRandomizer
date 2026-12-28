import { type ReactNode, useCallback, useSyncExternalStore } from "react";
import type { IIconPictures } from "./IIconPictures.ts";

/** What an icon of the game shows. */
interface IGameIconProperties {
    /** The pictures of the icons. */
    readonly Icons: IIconPictures;

    /** The name under which .NET saved the icon. */
    readonly Name: string;

    /** What shows in the place of an icon without a picture. */
    readonly children: ReactNode;
}

/**
 * An icon of the game, without a text of its own, because the name of what it stands for shows beside it. Its element
 * is empty until the app has read the picture.
 */
export function GameIcon(properties: IGameIconProperties): ReactNode {
    const { Icons: icons, Name: name, children } = properties;
    const follow = useCallback((changed: () => void) => icons.Follow(name, changed), [icons, name]);
    const state = useSyncExternalStore(follow, () => icons.StateOf(name));
    return <span className="game-icon">
        {state.Kind === "Read" && <img src={state.Address} alt="" draggable={false} onError={() => {
            icons.Refuse(name, state.Address);
        }} />}
        {state.Kind === "Missing" && children}
    </span>;
}