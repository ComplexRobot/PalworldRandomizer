import type { IGameArea } from "./IGameArea.js";
import type { IGameCharacter } from "./IGameCharacter.js";

/** The areas and the characters of the loaded game that the user can choose, in the order for the page. */
export interface IGameLists {
    /** Every area, each once, by the short names. */
    readonly Areas: readonly IGameArea[];

    /**
     * Every character, each once, in the order of the Paldeck, where a form without a number of its own has the place
     * of its Pal. The characters without a place there follow by their symbols.
     */
    readonly Characters: readonly IGameCharacter[];
}