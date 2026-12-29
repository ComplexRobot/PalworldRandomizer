import type { IGameArea } from "../Host/IGameArea.js";
import type { IGameCharacter } from "../Host/IGameCharacter.js";
import type { IGameLists } from "../Host/IGameLists.js";
import type { IListedMember } from "./IListedMember.ts";
import type { MemberKind } from "./MemberKind.ts";

/** What the tiles of all members show, by the key of the area or the symbol of the character. */
export type ListedMembers = ReadonlyMap<string, IListedMember>;

/** The area as its tile shows it. */
function ListedArea({ Key: key, Name: name }: IGameArea): IListedMember {
    return { Name: key, Title: name, TitleLanguage: null, Symbol: null, IsBoss: false, Kind: null, Icon: null };
}

/** The character as its tile shows it in the language of the code. */
function ListedCharacter(character: IGameCharacter, code: string): IListedMember {
    const { Symbol: symbol, IsBoss: isBoss, Kind: kind, Icon: icon } = character;
    const name = character.Names.get(code) ?? null;
    return {
        Name: symbol, Title: name ?? symbol, TitleLanguage: name === null ? null : code,
        Symbol: name === null ? null : symbol, IsBoss: isBoss, Kind: kind, Icon: icon,
    };
}

/** The tiles of the areas or the characters of the loaded game, with the names in the language of the code. */
export function ListedMembersOf(kind: MemberKind, lists: IGameLists, code: string): ListedMembers {
    const members = kind === "areas" ? lists.Areas.map(ListedArea)
        : lists.Characters.map(character => ListedCharacter(character, code));
    return new Map(members.map(member => [member.Name, member] as const));
}