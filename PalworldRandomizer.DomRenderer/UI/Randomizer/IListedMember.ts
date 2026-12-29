import type { CharacterKind } from "../Host/CharacterKind.js";
import type { IListedElement } from "./IListedElement.ts";

/** A member of a group as its tile shows it. */
export interface IListedMember {
    /** The key of the area or the symbol of the character, by which the settings know it. */
    readonly Name: string;

    /** The short name of the area, or the name of the character, which is its symbol when it has no other. */
    readonly Title: string;

    /** The code of the language of the title, or null when it belongs to none. */
    readonly TitleLanguage: string | null;

    /** The symbol of the character, or null when the title is all that the tile shows. */
    readonly Symbol: string | null;

    /** Whether the game data calls the character a boss, which makes it an alpha. */
    readonly IsBoss: boolean;

    /** The kind of bosses to which the character belongs, or null for none that has a word of its own. */
    readonly Kind: CharacterKind | null;

    /** The name of the icon of the character, or null when it has none. */
    readonly Icon: string | null;

    /** Its element types in the order of the game data, none, one or two. */
    readonly Elements: readonly IListedElement[];
}