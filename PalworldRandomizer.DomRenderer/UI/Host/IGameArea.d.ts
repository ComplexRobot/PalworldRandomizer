import type { IGameCharacter } from "./IGameCharacter.js";

/** An area of the loaded game that the randomizer can change. */
export interface IGameArea {
    /** The key by which .NET knows the area. */
    readonly Key: string;

    /** The short name that the app shows. */
    readonly Name: string;

    /** The internal name of the setting whose switch decides about the area, such as RandomizeField. */
    readonly Group: string;

    /** The lowest level of its characters by day and by night, or null for eggs, which have none. */
    readonly MinLevel: number | null;

    /** The highest level of its characters by day and by night, or null for eggs. */
    readonly MaxLevel: number | null;

    /** The characters that spawn there in the original game, each once, in the order of the characters. */
    readonly Characters: readonly IGameCharacter[];
}