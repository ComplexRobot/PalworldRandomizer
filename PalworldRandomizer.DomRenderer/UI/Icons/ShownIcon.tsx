import { useCallback, useSyncExternalStore } from "react";
import type { IIconPictures } from "./IIconPictures.ts";

/** The name of the icon, or null once the app knows that it has no picture of it. A null as the name stays null. */
export function useShownIcon(icons: IIconPictures, name: string | null): string | null {
    const follow = useCallback((changed: () => void) => name === null ? () => undefined : icons.Follow(name, changed),
        [icons, name]);
    const isMissing = useSyncExternalStore(follow, () => name !== null && icons.StateOf(name).Kind === "Missing");
    return isMissing ? null : name;
}