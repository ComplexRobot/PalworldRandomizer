import type { IGameCharacter } from "../../../PalworldRandomizer.DomRenderer/UI/Host/IGameCharacter.js";
import type { IGameLists } from "../../../PalworldRandomizer.DomRenderer/UI/Host/IGameLists.js";

/** The fields of the words of the game that hold a word for each value and not one word. */
const _wordLists: readonly string[] = ["Elements", "WorkKinds"];

/** Whether the count is none, one or more. */
function CountKind(count: number): string {
    return count === 0 ? "none" : count === 1 ? "one" : "several";
}

/** Whether a word is there. */
function WordKind(word: unknown): string {
    return word === null ? "null" : "a text";
}

/** Whether an icon is there, and the separator in its name, which differs between the systems. */
function IconKind(icon: string | null): string {
    return icon === null ? "null" : `a name with ${icon.includes("\\") ? "\\" : "/"}`;
}

/** In how many languages the character has a name. */
function NamesKind(names: IGameCharacter["Names"]): string {
    const count = [...names.values()].filter(name => name !== null).length;
    return count === 0 ? "in no language" : count === names.size ? "in every language" : "in some languages";
}

/** What the lists tell about the character, as far as the UI shows it in a way of its own. */
function CharacterKinds(character: IGameCharacter): readonly string[] {
    return [
        `Group ${character.Group}`, `IsBoss ${String(character.IsBoss)}`, `Kind ${String(character.Kind)}`,
        `Icon ${IconKind(character.Icon)}`, `Elements ${CountKind(character.Elements.length)}`,
        `IsNocturnal ${String(character.IsNocturnal)}`, `Rarity ${character.Rarity === 0 ? "0" : "above 0"}`,
        `WorkKinds ${CountKind(character.WorkKinds.length)}`, `IsInPalpedia ${String(character.IsInPalpedia)}`,
        `Names ${NamesKind(character.Names)}`,
    ].map(kind => `a character with ${kind}`);
}

/** The words of the lists that are there and those that are missing. */
function WordKinds(lists: IGameLists): readonly string[] {
    return [...lists.Words.values()].flatMap(words => [
        ...Object.entries(words).filter(([name]) => !_wordLists.includes(name))
            .map(([name, word]: [string, unknown]) => `the word ${name} as ${WordKind(word)}`),
        ...[...words.Elements.values()].map(word => `the word of an element type as ${WordKind(word)}`),
        ...[...words.WorkKinds.values()].map(word => `the word of a kind of work as ${WordKind(word)}`),
    ]);
}

/** Each kind of content that the lists of a game have, once. Texts, levels and numbers of one kind count as alike. */
export function ListKinds(lists: IGameLists): ReadonlySet<string> {
    return new Set([
        ...lists.Characters.flatMap(CharacterKinds),
        ...lists.Areas.flatMap(area => [
            `an area with Group ${area.Group}`, `an area with Levels ${CountKind(area.Levels.length)}`,
            `an area with Characters ${CountKind(area.Characters.length)}`,
        ]),
        ...lists.ElementTypes.map(value => `an element type with Icon ${IconKind(value.Icon)}`),
        ...lists.WorkKinds.map(value => `a kind of work with Icon ${IconKind(value.Icon)}`),
        `AlphaIcon ${IconKind(lists.AlphaIcon)}`, `NightIcon ${IconKind(lists.NightIcon)}`, ...WordKinds(lists),
    ]);
}