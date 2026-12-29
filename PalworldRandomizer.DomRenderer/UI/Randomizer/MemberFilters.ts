import type { IGameArea } from "../Host/IGameArea.js";
import type { IGameCharacter } from "../Host/IGameCharacter.js";
import type { IGameLists } from "../Host/IGameLists.js";
import type { IGameWords } from "../Host/IGameWords.js";
import type { IPicturedValue } from "../Host/IPicturedValue.js";
import type { FilterName } from "./FilterName.ts";
import type { IFilteredMember } from "./IFilteredMember.ts";
import type { IFilterValue } from "./IFilterValue.ts";
import type { IMemberFilter } from "./IMemberFilter.ts";

/** The number of levels in each range that the filter for the level offers. */
const _rangeLength = 10;

/** The place of the range that holds the level, where the first one is 0 and also holds a level below 1. */
function RangeAt(level: number): number {
    return Math.floor((Math.max(level, 1) - 1) / _rangeLength);
}

/** The places of the ranges that hold a level from the least to the greatest one. */
function RangesFrom(least: number, greatest: number): readonly number[] {
    const first = RangeAt(least);
    return Array.from(Array(RangeAt(greatest) - first + 1).keys(), offset => first + offset);
}

/** The ranges that hold a level of the area, such as that from 11 to 20. An area without a level has none. */
function LevelRanges({ Levels: levels }: IGameArea): readonly string[] {
    const places = new Set(levels.flatMap(([least, greatest]) => RangesFrom(least, greatest)));
    return Array.from(places, place => {
        const start = place * _rangeLength;
        return `${String(start + 1)}\u2013${String(start + _rangeLength)}`;
    });
}

/** The values of the area for each filter. */
export function AreaValues(area: IGameArea): IFilteredMember["Values"] {
    return new Map<FilterName, readonly string[]>([
        ["Level", LevelRanges(area)],
        ["Element", [...new Set(area.Characters.flatMap(character => character.Elements))]],
    ]);
}

/** The values of the character for each filter. */
export function CharacterValues(character: IGameCharacter): IFilteredMember["Values"] {
    return new Map<FilterName, readonly string[]>([
        ["Element", character.Elements],
        ["Alpha", character.IsBoss ? ["Alpha"] : []],
        ["Nocturnal", character.IsNocturnal ? ["Nocturnal"] : []],
        ["Rarity", [String(character.Rarity)]],
        ["WorkSuitability", character.WorkKinds],
    ]);
}

/** The value without a picture, under the word. */
function Worded(value: string, word: string | null): IFilterValue {
    return { Value: value, Word: word, Icon: null };
}

/** The values that members have, in the order of the known ones. Those that are not known follow. */
function InKnownOrder(held: ReadonlySet<string>, known: readonly string[]): readonly string[] {
    return [...new Set([...known, ...held])].filter(value => held.has(value));
}

/** The values in the order of the known ones, with the words of the game or else by their names, and with pictures. */
function PicturedValues(held: ReadonlySet<string>, known: readonly IPicturedValue[],
    words: ReadonlyMap<string, string | null> | undefined): readonly IFilterValue[] {
    return InKnownOrder(held, known.map(({ Name: name }) => name)).map(value => ({
        Value: value, Word: words?.get(value) ?? value,
        Icon: known.find(({ Name: name }) => name === value)?.Icon ?? null,
    }));
}

/** The values by the number with which each begins, which is also what the page calls them. */
function ByNumber(held: ReadonlySet<string>): readonly IFilterValue[] {
    return [...held].toSorted((first, second) => Number.parseInt(first, 10) - Number.parseInt(second, 10))
        .map(value => Worded(value, value));
}

/** The values that members have in the filter, as the page offers them with the words of its language. */
function OfferedValues(filter: FilterName, held: ReadonlySet<string>, lists: IGameLists,
    words: IGameWords | null): readonly IFilterValue[] {
    switch (filter) {
        case "Element":
            return PicturedValues(held, lists.ElementTypes, words?.Elements);
        case "WorkSuitability":
            return PicturedValues(held, lists.WorkKinds, words?.WorkKinds);
        case "Alpha":
            return [...held].map(value => ({ Value: value, Word: words?.Alpha ?? null, Icon: lists.AlphaIcon }));
        case "Rarity":
        case "Level":
            return ByNumber(held);
        case "Nocturnal":
            return [...held].map(value => ({ Value: value, Word: null, Icon: lists.NightIcon }));
        case "Selected":
            return [...held].map(value => Worded(value, null));
    }
}

/** The word of the game for the heading of the filter, or null when it has none that fits. */
function HeadingOf(filter: FilterName, words: IGameWords | null): string | null {
    const headings: Partial<Record<FilterName, string | null | undefined>> = {
        Element: words?.Element, WorkSuitability: words?.WorkSuitability, Alpha: words?.Alpha,
    };
    return headings[filter] ?? null;
}

/** The filters for the members with at least one value, with the words of the game in the language of the code. */
export function FiltersFor(members: readonly IFilteredMember[], lists: IGameLists,
    code: string): readonly IMemberFilter[] {
    const words = lists.Words.get(code) ?? null;
    const names = new Set(members.flatMap(member => [...member.Values.keys()]));
    const held = new Map<FilterName, ReadonlySet<string>>([...names].map(name =>
        [name, new Set(members.flatMap(member => member.Values.get(name) ?? []))] as const));
    const selected: readonly string[] = members.length === 0 ? [] : ["Selected"];
    return [...held, ["Selected", new Set(selected)] as const].filter(([, values]) => values.size > 0)
        .map(([name, values]) => ({
            Name: name, Heading: HeadingOf(name, words), Values: OfferedValues(name, values, lists, words),
        }));
}