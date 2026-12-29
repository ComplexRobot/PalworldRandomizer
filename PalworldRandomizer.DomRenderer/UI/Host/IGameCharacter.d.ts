import type { CharacterKind } from "./CharacterKind.js";

/** A character of the loaded game that the randomizer can place. */
export interface IGameCharacter {
    /** The internal symbol, which is the name of its row in the game files. */
    readonly Symbol: string;

    /** The internal name of the setting whose switch decides about the character, such as SpawnPals. */
    readonly Group: string;

    /** Whether the game data calls it a boss, for which the word of the game is alpha. */
    readonly IsBoss: boolean;

    /** Its kind, or null when it is no boss or the game has no word for its kind. */
    readonly Kind: CharacterKind | null;

    /** The name under which .NET saved its icon, or null when it has none. */
    readonly Icon: string | null;

    /** The names of its element types in the game data, none, one or two. */
    readonly Elements: readonly string[];

    /** Whether it is active at night. */
    readonly IsNocturnal: boolean;

    /** Its rarity, a number from 0 on. A boss form has that of its Pal. The game has no words for the steps. */
    readonly Rarity: number;

    /** The names of its kinds of work suitability in the game data, in the order of the game. */
    readonly WorkKinds: readonly string[];

    /** Whether it has a place in the Palpedia, by a number of its own or by that of its Pal. */
    readonly IsInPalpedia: boolean;

    /** Its name in each language of the app by the code of the language, null where it has no usable one. */
    readonly Names: ReadonlyMap<string, string | null>;
}