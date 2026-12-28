/** A character of the loaded game that the randomizer can place. */
export interface IGameCharacter {
    /** The internal symbol, which is the name of its row in the game files. */
    readonly Symbol: string;

    /** The internal name of the setting whose switch decides about the character, such as SpawnPals. */
    readonly Group: string;
}