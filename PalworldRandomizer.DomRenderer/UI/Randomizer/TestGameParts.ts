import type { IGameArea } from "../Host/IGameArea.js";
import type { IGameCharacter } from "../Host/IGameCharacter.js";
import type { IGameLists } from "../Host/IGameLists.js";

/** The area of the key and the group, whose short name is its key. */
export function AreaOf(key: string, group: string): IGameArea {
    return { Key: key, Name: key, Group: group, Levels: [[1, 2]], Characters: [] };
}

/** The lists of a made-up game with the areas and the characters, and without words and symbols of the game. */
export function GameOf(areas: readonly IGameArea[], characters: readonly IGameCharacter[]): IGameLists {
    return {
        Areas: areas, Characters: characters, ElementTypes: [], WorkKinds: [], AlphaIcon: null, NightIcon: null,
        Words: new Map(),
    };
}