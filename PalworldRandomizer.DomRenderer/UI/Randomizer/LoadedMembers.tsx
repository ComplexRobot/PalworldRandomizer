import { useMemo } from "react";
import type { IGameLists } from "../Host/IGameLists.js";
import type { ILoadedMembers } from "./ILoadedMembers.ts";
import type { IMemberQuery } from "./IMemberQuery.ts";
import { ListedMembersOf } from "./ListedMembers.ts";
import { MemberFactsOf } from "./MemberFacts.ts";
import type { MemberKind } from "./MemberKind.ts";
import { IsFiltering, ShownMembers } from "./ShownMembers.ts";

/** What a list shows of the lists of the game for the query, or null while no game is loaded. */
export function useLoadedMembers(kind: MemberKind, lists: IGameLists | null, code: string,
    query: IMemberQuery): ILoadedMembers | null {
    const facts = useMemo(() => lists === null ? null : MemberFactsOf(kind, lists, code), [kind, lists, code]);
    const listed = useMemo(() => lists === null ? null : ListedMembersOf(kind, lists, code), [kind, lists, code]);
    return useMemo(() => {
        if (facts === null || listed === null) {
            return null;
        }

        const names = ShownMembers(facts, query);
        const groups = new Map(Array.from(names, ([group, held]) =>
            [group, held.map(name => listed.get(name)).filter(member => member !== undefined)] as const));
        return { Facts: facts, IsFiltering: IsFiltering(facts, query), Names: names, Groups: groups };
    }, [facts, listed, query]);
}