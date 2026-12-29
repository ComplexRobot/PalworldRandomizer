import { useDeferredValue, useMemo } from "react";
import type { IGroupsView } from "./IGroupsView.ts";
import type { ILoadedMembers } from "./ILoadedMembers.ts";
import { FirstTiles, type OpenTiles, OpenTilesOf } from "./OpenTiles.ts";

/**
 * The tiles that the page draws now. A new page has all of them at once. After a change that adds hundreds, the page
 * first shows those at its top, where the tools are, and the others follow without holding up the user.
 */
export function useDrawnTiles(loaded: ILoadedMembers | null, view: IGroupsView): OpenTiles {
    const tiles = useMemo(() => OpenTilesOf(loaded, view), [loaded, view]);
    const before = useDeferredValue(tiles);
    return useMemo(() => FirstTiles(tiles, before), [tiles, before]);
}