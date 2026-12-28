import type { IGameArea } from "./IGameArea.js";
import type { IGameCharacter } from "./IGameCharacter.js";

/** The areas and the characters of the loaded game that the user can choose. */
export interface IGameLists {
    /** Every area, each once. */
    readonly Areas: readonly IGameArea[];

    /** Every character, each once. */
    readonly Characters: readonly IGameCharacter[];
}