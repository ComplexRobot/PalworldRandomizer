import type { IGameArea } from "../Host/IGameArea.js";
import type { IGameCharacter } from "../Host/IGameCharacter.js";
import type { IGameLists } from "../Host/IGameLists.js";
import { MatchesSearch } from "../Shared/MatchesSearch.ts";
import type { IListedMember } from "./IListedMember.ts";
import type { MemberKind } from "./MemberKind.ts";

/** The members of each group that has any, by the internal name of its setting, in the order of the game lists. */
export type ListedMembers = ReadonlyMap<string, readonly IListedMember[]>;

/** The area as its tile shows it. */
function ListedArea({ Key: key, Name: name }: IGameArea): IListedMember {
    return { Name: key, Title: name, TitleLanguage: null, Symbol: null, IsBoss: false, Icon: null };
}

/** The character as its tile shows it in the language of the code. */
function ListedCharacter(character: IGameCharacter, code: string): IListedMember {
    const { Symbol: symbol, IsBoss: isBoss, Icon: icon } = character;
    const name = character.Names.get(code) ?? null;
    return {
        Name: symbol, Title: name ?? symbol, TitleLanguage: name === null ? null : code,
        Symbol: name === null ? null : symbol, IsBoss: isBoss, Icon: icon,
    };
}

/** The members by their groups, each as the function gives its tile. */
function InGroups<Member extends IGameArea | IGameCharacter>(members: readonly Member[],
    listed: (member: Member) => IListedMember): ListedMembers {
    return new Map(Array.from(Map.groupBy(members, member => member.Group),
        ([group, held]) => [group, held.map(listed)] as const));
}

/** The areas or the characters of the loaded game by their groups, with the names in the language of the code. */
export function ListedMembersOf(kind: MemberKind, lists: IGameLists, code: string): ListedMembers {
    return kind === "areas" ? InGroups(lists.Areas, ListedArea)
        : InGroups(lists.Characters, character => ListedCharacter(character, code));
}

/** The members whose title or symbol matches the search. A group without one is missing. */
export function MatchingMembers(members: ListedMembers, searchText: string): ListedMembers {
    if (searchText.trim() === "") {
        return members;
    }

    const matches = MatchesSearch(searchText);
    return new Map(Array.from(members, ([group, held]) =>
        [group, held.filter(({ Title: title, Symbol: symbol }) => matches(title) || matches(symbol ?? ""))] as const)
        .filter(([, held]) => held.length > 0));
}