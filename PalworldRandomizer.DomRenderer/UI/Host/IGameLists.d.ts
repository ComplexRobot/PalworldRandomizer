import type { IGameArea } from "./IGameArea.js";
import type { IGameCharacter } from "./IGameCharacter.js";
import type { IGameWords } from "./IGameWords.js";
import type { IPicturedValue } from "./IPicturedValue.js";

/** The areas and the characters of the loaded game that the user can choose, in the order for the page. */
export interface IGameLists {
    /** Every area, each once, by the short names. */
    readonly Areas: readonly IGameArea[];

    /**
     * Every character, each once, in the order of the Palpedia, where a form without a number of its own has the
     * place of its Pal. The characters without a place there follow by their symbols.
     */
    readonly Characters: readonly IGameCharacter[];

    /** Every element type, in the order of the game. */
    readonly ElementTypes: readonly IPicturedValue[];

    /** Every kind of work suitability, in the order of the game. */
    readonly WorkKinds: readonly IPicturedValue[];

    /** The name under which .NET saved the symbol of the game for an alpha, or null when it has none. */
    readonly AlphaIcon: string | null;

    /** The name under which .NET saved the symbol of the game for the night, or null when it has none. */
    readonly NightIcon: string | null;

    /** The words of the game in each language of the app by the code of the language. */
    readonly Words: ReadonlyMap<string, IGameWords>;
}