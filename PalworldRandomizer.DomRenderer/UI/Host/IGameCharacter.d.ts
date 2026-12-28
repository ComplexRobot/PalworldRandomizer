/** A character of the loaded game that the randomizer can place. */
export interface IGameCharacter {
    /** The internal symbol, which is the name of its row in the game files. */
    readonly Symbol: string;

    /** The internal name of the setting whose switch decides about the character, such as SpawnPals. */
    readonly Group: string;

    /** Whether the game data calls it a boss. */
    readonly IsBoss: boolean;

    /** The name under which .NET saved its icon, or null when it has none. */
    readonly Icon: string | null;

    /** Its name in each language of the app by the code of the language, null where it has no usable one. */
    readonly Names: ReadonlyMap<string, string | null>;
}