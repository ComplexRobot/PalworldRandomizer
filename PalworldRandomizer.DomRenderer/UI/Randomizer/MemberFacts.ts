import type { IGameArea } from "../Host/IGameArea.js";
import type { IGameCharacter } from "../Host/IGameCharacter.js";
import type { IGameLists } from "../Host/IGameLists.js";
import type { IFilteredMember } from "./IFilteredMember.ts";
import type { IMemberFacts } from "./IMemberFacts.ts";
import { AreaValues, CharacterValues, FiltersFor } from "./MemberFilters.ts";
import type { MemberKind } from "./MemberKind.ts";
import { AreaOrders, CharacterOrders, type MemberOrders } from "./MemberOrders.ts";

/** The texts in which the search finds the character: its symbol and its name in the language of the code. */
function CharacterTexts({ Symbol: symbol, Names: names }: IGameCharacter, code: string): readonly string[] {
    return [symbol, names.get(code) ?? symbol];
}

/** The area, which the search also finds by the characters that spawn there. */
function FilteredArea(area: IGameArea, code: string): IFilteredMember {
    const texts = area.Characters.flatMap(character => CharacterTexts(character, code));
    return {
        Name: area.Key, Group: area.Group, SearchTexts: [...new Set([area.Name, ...texts])], Values: AreaValues(area),
    };
}

/** The character with its name in the language of the code. */
function FilteredCharacter(character: IGameCharacter, code: string): IFilteredMember {
    return {
        Name: character.Symbol, Group: character.Group, SearchTexts: CharacterTexts(character, code),
        Values: CharacterValues(character),
    };
}

/** The facts of the members in these orders, each of which the function gives as the search and the filters see it. */
function FactsOf<Member>(orders: MemberOrders<Member>, filtered: (member: Member) => IFilteredMember,
    lists: IGameLists, code: string): IMemberFacts {
    const [first] = orders.values();
    const known = new Map((first?.Forward ?? []).map(member => [member, filtered(member)] as const));
    const inOrder = new Map(Array.from(orders, ([order, { Forward: forward, Reversed: reversed }]) =>
        [order, [forward, reversed].map(members => members.flatMap(member => known.get(member) ?? []))] as const));
    return {
        Orders: [...orders.keys()],
        Filters: FiltersFor([...known.values()], lists, code),

        /** Every member in the order, or the other way round. */
        MembersBy(order, isReversed) {
            const members = inOrder.get(order)?.[isReversed ? 1 : 0];

            if (members === undefined) {
                throw new Error(`The members do not have the order ${order}.`);
            }

            return members;
        },
    };
}

/**
 * The areas or the characters of the loaded game as the page sorts and filters them in the language of the code. This
 * sorts them in every order, so that no change of the user has to, and is needed once for each language and game.
 */
export function MemberFactsOf(kind: MemberKind, lists: IGameLists, code: string): IMemberFacts {
    return kind === "areas"
        ? FactsOf(AreaOrders(lists.Areas, code), area => FilteredArea(area, code), lists, code)
        : FactsOf(CharacterOrders(lists.Characters, code),
            character => FilteredCharacter(character, code), lists, code);
}