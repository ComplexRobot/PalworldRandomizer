import { useDeferredValue, useMemo, useState } from "react";
import type { IGroupsView } from "./IGroupsView.ts";
import type { ILoadedMembers } from "./ILoadedMembers.ts";
import { FirstTiles, type OpenTiles, OpenTilesOf } from "./OpenTiles.ts";

/** A change of the tiles that the page draws in two steps. */
interface ITileChange {
    /** All tiles after the change. */
    readonly All: OpenTiles;

    /** Those of them that the page draws first. */
    readonly First: OpenTiles;
}

/**
 * The tiles that the page draws now. A new page has all of them at once. After a change that adds hundreds, the page
 * first shows those at its top, where the tools are, and the others follow without holding up the user. When the next
 * change comes before they do, the page has only the first ones of the change before.
 */
export function useDrawnTiles(loaded: ILoadedMembers | null, view: IGroupsView): OpenTiles {
    const tiles = useMemo(() => OpenTilesOf(loaded, view), [loaded, view]);
    const complete = useDeferredValue(tiles);
    const [change, setChange] = useState<ITileChange>({ All: tiles, First: tiles });

    if (change.All !== tiles) {
        const present = complete === change.All ? change.All : change.First;
        setChange({ All: tiles, First: FirstTiles(tiles, present) });
    }

    return complete === tiles ? tiles : change.First;
}