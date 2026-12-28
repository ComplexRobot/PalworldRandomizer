import type { IGameLists } from "../Host/IGameLists.js";

/** The names of the members that each group has in the loaded game, by the internal name of the setting. */
export type GroupMembers = ReadonlyMap<string, readonly string[]>;

/** The members of each group in the lists of the game: the keys of its areas or the symbols of its characters. */
export function MembersIn({ Areas: areas, Characters: characters }: IGameLists): GroupMembers {
    const members = [
        ...areas.map(({ Group: group, Key: name }) => [group, name] as const),
        ...characters.map(({ Group: group, Symbol: name }) => [group, name] as const),
    ];
    return new Map(Array.from(Map.groupBy(members, ([group]) => group),
        ([group, held]) => [group, held.map(([, name]) => name)] as const));
}