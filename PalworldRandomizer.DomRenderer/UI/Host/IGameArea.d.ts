import type { IGameCharacter } from "./IGameCharacter.js";

/** An area of the loaded game that the randomizer can change. */
export interface IGameArea {
    /** The key by which .NET knows the area. */
    readonly Key: string;

    /** The short name that the app shows. */
    readonly Name: string;

    /** The internal name of the setting whose switch decides about the area, such as RandomizeField. */
    readonly Group: string;

    /**
     * The levels that its characters can have by day and by night, as the lowest and the highest of each unbroken row
     * of levels, in ascending order. Eggs have none.
     */
    readonly Levels: readonly (readonly [number, number])[];

    /** The characters that spawn there in the original game, each once, in the order of the characters. */
    readonly Characters: readonly IGameCharacter[];
}