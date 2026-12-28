import type { IGameArea } from "../UI/Host/IGameArea.js";
import type { IGameCharacter } from "../UI/Host/IGameCharacter.js";
import type { IGameLists } from "../UI/Host/IGameLists.js";
import { FieldsOf, IsNumber, IsText, IsTextOrNull, type MessageFields, ValueOf } from "./MessageFields.ts";

/** Whether the value is a list. */
function IsList(value: unknown): value is readonly unknown[] {
    return Array.isArray(value);
}

/** Whether the value is a list of texts. */
function IsTextList(value: unknown): value is readonly string[] {
    return IsList(value) && value.every(IsText);
}

/** Whether the value is true or false. */
function IsSwitch(value: unknown): value is boolean {
    return typeof value === "boolean";
}

/** The area that the fields describe. */
function AreaIn(fields: MessageFields): IGameArea {
    return {
        Key: ValueOf(fields, "Key", IsText), Name: ValueOf(fields, "Name", IsText),
        Group: ValueOf(fields, "Group", IsText),
    };
}

/** The character that the fields describe, without its names, which the message holds in lists of their own. */
function CharacterIn(fields: MessageFields): Omit<IGameCharacter, "Names"> {
    return {
        Symbol: ValueOf(fields, "Symbol", IsText), Group: ValueOf(fields, "Group", IsText),
        IsBoss: ValueOf(fields, "IsBoss", IsSwitch), Icon: ValueOf(fields, "Icon", IsTextOrNull),
    };
}

/** The text at the place, or null when the place is null. */
function TextAt(texts: readonly string[], place: unknown): string | null {
    if (place === null) {
        return null;
    }

    const text = IsNumber(place) ? texts[place] : undefined;

    if (text === undefined) {
        throw new TypeError(`No text has the place ${JSON.stringify(place)}.`);
    }

    return text;
}

/**
 * The code of each language with the names of all characters in it, in the order of the characters. The message gives
 * the place of each name among the texts.
 */
function NamesIn(fields: MessageFields, count: number): readonly (readonly [string, readonly (string | null)[]])[] {
    const texts = ValueOf(fields, "Texts", IsTextList);
    return Array.from(FieldsOf(fields.get("Names")), ([language, places]) => {
        if (!IsList(places) || places.length !== count) {
            throw new TypeError(`The language ${language} does not have one name for each character.`);
        }

        return [language, places.map(place => TextAt(texts, place))] as const;
    });
}

/**
 * Reads the lists of the loaded game, as GameLists.cs writes them. Throws an error that tells what is wrong when the
 * value holds none.
 */
export function ReadGameLists(value: unknown): IGameLists {
    const fields = FieldsOf(value);
    const characters = ValueOf(fields, "Characters", IsList).map(character => CharacterIn(FieldsOf(character)));
    const names = NamesIn(fields, characters.length);
    return {
        Areas: ValueOf(fields, "Areas", IsList).map(area => AreaIn(FieldsOf(area))),
        Characters: characters.map((character, index) => ({
            ...character,
            Names: new Map(names.map(([language, held]) => [language, held[index] ?? null] as const)),
        })),
    };
}