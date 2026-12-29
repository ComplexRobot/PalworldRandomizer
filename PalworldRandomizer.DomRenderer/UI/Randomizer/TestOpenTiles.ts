import type { IListedMember } from "./IListedMember.ts";
import type { OpenTiles } from "./OpenTiles.ts";

/** The most tiles that the page adds at once. */
export const MostNewTiles = 120;

/** A group with as many tiles as the number says, whose names start with that of the group. */
export function Group(name: string, count: number): readonly [string, readonly IListedMember[]] {
    return [name, Array.from(Array(count).keys(), place => ({
        Name: `${name}${String(place)}`, Title: name, TitleLanguage: null, Symbol: null, IsBoss: false, Kind: null,
        Icon: null, Elements: [],
    }))];
}

/** How many tiles each group has. */
export function Counts(tiles: OpenTiles): readonly number[] {
    return Array.from(tiles.values(), held => held.length);
}