import { IsGroupOpen } from "./GroupsView.ts";
import type { IGroupsView } from "./IGroupsView.ts";
import type { IListedMember } from "./IListedMember.ts";
import type { ILoadedMembers } from "./ILoadedMembers.ts";

/** What the tiles of the open groups show, by the internal names of the groups. */
export type OpenTiles = ReadonlyMap<string, readonly IListedMember[]>;

/** The most tiles that the page adds at once, which are more than most screens hold. */
const _mostNewTiles = 120;

/** The tiles of the groups that are open, or none before the game is loaded. */
export function OpenTilesOf(loaded: ILoadedMembers | null, view: IGroupsView): OpenTiles {
    if (loaded === null) {
        return new Map();
    }

    return new Map([...loaded.Groups].filter(([group]) => IsGroupOpen(view, loaded.IsFiltering, group)));
}

/**
 * The tiles that the page draws first while it has the present ones: those of them that stay, and the first new ones.
 * The others would hold up the change by more than a tenth of a second.
 */
export function FirstTiles(tiles: OpenTiles, present: OpenTiles): OpenTiles {
    const names = new Set([...present.values()].flat().map(({ Name: name }) => name));
    const added = [...tiles.values()].flat().map(({ Name: name }) => name).filter(name => !names.has(name));

    if (added.length <= _mostNewTiles) {
        return tiles;
    }

    const later = new Set(added.slice(_mostNewTiles));
    return new Map(Array.from(tiles, ([group, held]) =>
        [group, held.filter(({ Name: name }) => !later.has(name))] as const));
}