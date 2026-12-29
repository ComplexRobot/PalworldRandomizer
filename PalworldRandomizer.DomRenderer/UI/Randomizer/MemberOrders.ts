import type { IGameArea } from "../Host/IGameArea.js";
import type { IGameCharacter } from "../Host/IGameCharacter.js";
import type { MemberOrder } from "./MemberOrder.ts";

/** The members in both directions of an order. */
interface IDirections<Member> {
    /** The members as they stand first. */
    readonly Forward: readonly Member[];

    /** The members the other way round, in which those without a value come last too. */
    readonly Reversed: readonly Member[];
}

/** The directions of each order that the members have, the default order first. */
export type MemberOrders<Member> = ReadonlyMap<MemberOrder, IDirections<Member>>;

/** Compares texts by the rules of the language. A number in a text counts by its value. */
function TextOrder(code: string): (first: string, second: string) => number {
    return new Intl.Collator(code, { numeric: true }).compare;
}

/**
 * The directions of the order in which the function compares members. In both, equal members stand as they are given,
 * and so do those without a value, which come after all others.
 */
function DirectionsOf<Member>(members: readonly Member[], hasValue: (member: Member) => boolean,
    compare: (first: Member, second: Member) => number): IDirections<Member> {
    const valued = members.filter(hasValue);
    const others = members.filter(member => !hasValue(member));
    return {
        Forward: [...valued.toSorted(compare), ...others],
        Reversed: [...valued.toSorted((first, second) => compare(second, first)), ...others],
    };
}

/** The directions of the order of the Palpedia, in which the characters are given. */
function PalpediaDirections(characters: readonly IGameCharacter[]): IDirections<IGameCharacter> {
    const placed = characters.filter(character => character.IsInPalpedia);
    const others = characters.filter(character => !character.IsInPalpedia);
    return { Forward: [...placed, ...others], Reversed: [...placed.toReversed(), ...others] };
}

/** The orders of the characters, given in that of the Palpedia, whose names are in the language of the code. */
export function CharacterOrders(characters: readonly IGameCharacter[], code: string): MemberOrders<IGameCharacter> {
    const compare = TextOrder(code);
    const bySymbol = characters.toSorted((first, second) => compare(first.Symbol, second.Symbol));
    return new Map<MemberOrder, IDirections<IGameCharacter>>([
        ["Palpedia", PalpediaDirections(characters)],
        ["Name", DirectionsOf(bySymbol, ({ Names: names }) => typeof names.get(code) === "string",
            (first, second) => compare(first.Names.get(code) ?? "", second.Names.get(code) ?? ""))],
        ["Rarity", DirectionsOf(characters, () => true, (first, second) => first.Rarity - second.Rarity)],
    ]);
}

/** The lowest level of the area, or null for one without a level. */
function LowestLevel({ Levels: [lowest] }: IGameArea): number | null {
    return lowest?.[0] ?? null;
}

/** The orders of the areas, whose names stand by the rules of the language of the code. */
export function AreaOrders(areas: readonly IGameArea[], code: string): MemberOrders<IGameArea> {
    const compare = TextOrder(code);
    const byKey = areas.toSorted((first, second) => compare(first.Key, second.Key));
    const byName = DirectionsOf(byKey, () => true, (first, second) => compare(first.Name, second.Name));
    return new Map<MemberOrder, IDirections<IGameArea>>([
        ["Name", byName],
        ["Level", DirectionsOf(byName.Forward, area => LowestLevel(area) !== null,
            (first, second) => (LowestLevel(first) ?? 0) - (LowestLevel(second) ?? 0))],
    ]);
}