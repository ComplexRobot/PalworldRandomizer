import type { CharacterKind } from "../UI/Host/CharacterKind.js";
import type { IGameArea } from "../UI/Host/IGameArea.js";
import type { IGameCharacter } from "../UI/Host/IGameCharacter.js";
import type { IGameLists } from "../UI/Host/IGameLists.js";
import type { IGameWords } from "../UI/Host/IGameWords.js";
import type { IPicturedValue } from "../UI/Host/IPicturedValue.js";
import { FieldsOf, IsNumber, IsText, IsTextOrNull, type MessageFields, ValueOf } from "./MessageFields.ts";

/** A name in each language of the app by the code of the language. */
type NameMap = IGameCharacter["Names"];

/** What the characters refer to by its place in a list of the message. */
interface IReferredLists {
    /** The names of the element types. */
    readonly Elements: readonly string[];

    /** The kinds of work suitability for each number that a character gives for them. */
    readonly WorkKinds: (work: number) => readonly string[];

    /** The names of each character, by the place that the character gives. */
    readonly Names: readonly NameMap[];
}

/** Every kind of boss that the game has a word for. */
const _kinds: Readonly<Record<CharacterKind, true>> = { Predator: true, HumanBoss: true, TowerBoss: true };

/** Whether the value is a list. */
function IsList(value: unknown): value is readonly unknown[] {
    return Array.isArray(value);
}

/** Whether the value is a list of texts. */
function IsTextList(value: unknown): value is readonly string[] {
    return IsList(value) && value.every(IsText);
}

/** Whether the value is a list of numbers. */
function IsNumberList(value: unknown): value is readonly number[] {
    return IsList(value) && value.every(IsNumber);
}

/** Whether the value is a list of pairs of numbers. */
function IsPairList(value: unknown): value is readonly (readonly [number, number])[] {
    return IsList(value) && value.every(pair => IsNumberList(pair) && pair.length === 2);
}

/** Whether the value is a number or null. */
function IsNumberOrNull(value: unknown): value is number | null {
    return value === null || IsNumber(value);
}

/** Whether the value is true or false. */
function IsBoolean(value: unknown): value is boolean {
    return typeof value === "boolean";
}

/** Whether the value is a kind of boss or null. */
function IsKindOrNull(value: unknown): value is CharacterKind | null {
    return value === null || (IsText(value) && Object.hasOwn(_kinds, value));
}

/** The item at the place in the list of that name. */
function ItemAt<Item>(items: readonly Item[], place: number, name: string): Item {
    const item = items[place];

    if (item === undefined) {
        throw new TypeError(`The list ${name} has no place ${String(place)}.`);
    }

    return item;
}

/** The area that the fields describe. */
function AreaIn(fields: MessageFields, characters: readonly IGameCharacter[]): IGameArea {
    return {
        Key: ValueOf(fields, "Key", IsText), Name: ValueOf(fields, "Name", IsText),
        Group: ValueOf(fields, "Group", IsText), Levels: ValueOf(fields, "Levels", IsPairList),
        Characters: ValueOf(fields, "Characters", IsNumberList).map(place => ItemAt(characters, place, "Characters")),
    };
}

/** The character that the fields describe. */
function CharacterIn(fields: MessageFields, lists: IReferredLists): IGameCharacter {
    return {
        Symbol: ValueOf(fields, "Symbol", IsText), Group: ValueOf(fields, "Group", IsText),
        IsBoss: ValueOf(fields, "IsBoss", IsBoolean), Kind: ValueOf(fields, "Kind", IsKindOrNull),
        Icon: ValueOf(fields, "Icon", IsTextOrNull),
        Elements: ValueOf(fields, "Elements", IsNumberList)
            .map(place => ItemAt(lists.Elements, place, "ElementTypes")),
        IsNocturnal: ValueOf(fields, "IsNocturnal", IsBoolean), Rarity: ValueOf(fields, "Rarity", IsNumber),
        WorkKinds: lists.WorkKinds(ValueOf(fields, "Work", IsNumber)),
        IsInPalpedia: ValueOf(fields, "IsInPalpedia", IsBoolean),
        Names: ItemAt(lists.Names, ValueOf(fields, "Names", IsNumber), "Names"),
    };
}

/** The text at the place, or null when the place is null. */
function TextAt(texts: readonly string[], place: number | null): string | null {
    return place === null ? null : ItemAt(texts, place, "Texts");
}

/**
 * The names that the message holds, each a list with the place of the text in each language. Characters that share all
 * of their names share one of these lists.
 */
function NamesIn(fields: MessageFields): readonly NameMap[] {
    const languages = ValueOf(fields, "Languages", IsTextList);
    const texts = ValueOf(fields, "Texts", IsTextList);
    return ValueOf(fields, "Names", IsList).map(places => {
        if (!IsList(places) || places.length !== languages.length || !places.every(IsNumberOrNull)) {
            throw new TypeError("The list Names does not have one place for each language.");
        }

        return new Map(languages.map((language, index) =>
            [language, TextAt(texts, ItemAt(places, index, "Names"))] as const));
    });
}

/**
 * Gives the kinds for the number of a character, in which the lowest bit stands for the first of these kinds. Most
 * characters share their number with others, so each number is worked out once.
 */
function WorkReaderOf(kinds: readonly string[]): (work: number) => readonly string[] {
    const known = new Map<number, readonly string[]>();
    return work => {
        const held = known.get(work);

        if (held !== undefined) {
            return held;
        }

        if (!Number.isInteger(work) || work < 0 || work >= 2 ** kinds.length) {
            throw new TypeError(`The kinds of work suitability have no number ${String(work)}.`);
        }

        const found = kinds.filter(kind => Math.floor(work / (2 ** kinds.indexOf(kind))) % 2 === 1);
        known.set(work, found);
        return found;
    };
}

/** The word for each name, of which the field holds as many in the same order. */
function WordsFor(names: readonly string[], fields: MessageFields, field: string): ReadonlyMap<string, string | null> {
    const words = ValueOf(fields, field, IsList);

    if (words.length !== names.length || !words.every(IsTextOrNull)) {
        throw new TypeError(`The field ${field} does not have one word for each name.`);
    }

    return new Map(names.map((name, index) => [name, words[index] ?? null] as const));
}

/** The word of the name, or null when the game has none. */
function WordIn(fields: MessageFields, name: keyof IGameWords): string | null {
    return ValueOf(fields, name, IsTextOrNull);
}

/** The words that the fields describe. */
function WordsIn(fields: MessageFields, elements: readonly string[], workKinds: readonly string[]): IGameWords {
    return {
        Alpha: WordIn(fields, "Alpha"), Predator: WordIn(fields, "Predator"), HumanBoss: WordIn(fields, "HumanBoss"),
        TowerBoss: WordIn(fields, "TowerBoss"), Element: WordIn(fields, "Element"),
        WorkSuitability: WordIn(fields, "WorkSuitability"), Level: WordIn(fields, "Level"),
        PalpediaNumber: WordIn(fields, "PalpediaNumber"),
        Elements: WordsFor(elements, fields, "Elements"), WorkKinds: WordsFor(workKinds, fields, "WorkKinds"),
    };
}

/** The values with their pictures that the field holds. */
function PicturedValuesIn(fields: MessageFields, field: string): readonly IPicturedValue[] {
    return ValueOf(fields, field, IsList).map(value => FieldsOf(value)).map(value =>
        ({ Name: ValueOf(value, "Name", IsText), Icon: ValueOf(value, "Icon", IsTextOrNull) }));
}

/**
 * Reads the lists of the loaded game, as GameLists.cs writes them. Throws an error that tells what is wrong when the
 * value holds none.
 */
export function ReadGameLists(value: unknown): IGameLists {
    const fields = FieldsOf(value);
    const elementTypes = PicturedValuesIn(fields, "ElementTypes");
    const workKinds = PicturedValuesIn(fields, "WorkKinds");
    const elements = elementTypes.map(({ Name: name }) => name);
    const kinds = workKinds.map(({ Name: name }) => name);
    const lists: IReferredLists = {
        Elements: elements, WorkKinds: WorkReaderOf(kinds), Names: NamesIn(fields),
    };
    const characters = ValueOf(fields, "Characters", IsList)
        .map(character => CharacterIn(FieldsOf(character), lists));
    return {
        Areas: ValueOf(fields, "Areas", IsList).map(area => AreaIn(FieldsOf(area), characters)),
        Characters: characters,
        ElementTypes: elementTypes,
        WorkKinds: workKinds,
        AlphaIcon: ValueOf(fields, "AlphaIcon", IsTextOrNull),
        NightIcon: ValueOf(fields, "NightIcon", IsTextOrNull),
        Words: new Map(Object.entries(FieldsOf(fields.Words)).map(([language, words]) =>
            [language, WordsIn(FieldsOf(words), elements, kinds)] as const)),
    };
}