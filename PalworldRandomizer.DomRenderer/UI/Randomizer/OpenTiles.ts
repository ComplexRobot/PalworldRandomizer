import { IsGroupOpen } from "./GroupsView.ts";
import type { IGroupsView } from "./IGroupsView.ts";
import type { IListedMember } from "./IListedMember.ts";
import type { ILoadedMembers } from "./ILoadedMembers.ts";

/** What the tiles of the open groups show, by the internal names of the groups. */
export type OpenTiles = ReadonlyMap<string, readonly IListedMember[]>;

/** The most tiles that the page adds at once, which are more than most screens hold. */
const _mostNewTiles = 200;

/** The tiles of the groups that are open, or none before the game is loaded. */
export function OpenTilesOf(loaded: ILoadedMembers | null, view: IGroupsView): OpenTiles {
    return new Map([...loaded?.Groups ?? []]
        .filter(([group]) => IsGroupOpen(view, loaded?.IsFiltering === true, group)));
}

/**
 * The tiles that the page draws first when others showed before: those that it has already, and the first new ones. The
 * others would hold up the change by more than a tenth of a second.
 */
export function FirstTiles(tiles: OpenTiles, before: OpenTiles): OpenTiles {
    const present = new Set([...before.values()].flat().map(({ Name: name }) => name));
    const added = [...tiles.values()].flat().map(({ Name: name }) => name).filter(name => !present.has(name));

    if (added.length <= _mostNewTiles) {
        return tiles;
    }

    const later = new Set(added.slice(_mostNewTiles));
    return new Map(Array.from(tiles, ([group, held]) =>
        [group, held.filter(({ Name: name }) => !later.has(name))] as const));
}