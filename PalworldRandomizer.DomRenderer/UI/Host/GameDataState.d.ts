import type { GameFileState } from "./GameFileState.js";
import type { IGameLists } from "./IGameLists.js";

/** How far the test of the game files and the loading of their data are. */
export type GameDataState = {
    /** .NET is not running yet, and the test begins once it does. */
    readonly Kind: "Waiting";
} | {
    /** .NET cannot run, did not start or ended. The test begins should it run later. */
    readonly Kind: "Stopped";
} | {
    /** The test has begun. */
    readonly Kind: "Testing";
} | {
    /** At least one file did not pass. */
    readonly Kind: "Refused";

    /** The state of the archive. */
    readonly Archive: GameFileState;

    /** The state of the mapping file. */
    readonly Mappings: GameFileState;

    /** The version of the game, or null when the archive gave none. */
    readonly GameVersion: string | null;

    /** The text of the error for the error log, or null when the host logged the error itself. */
    readonly Error: string | null;
} | {
    /** Both files passed, and the loading has begun. */
    readonly Kind: "Loading";

    /** The version of the game. */
    readonly GameVersion: string;
} | {
    /** The game data is loaded. */
    readonly Kind: "Ready";

    /** The version of the game. */
    readonly GameVersion: string;

    /** The areas and the characters of the game. */
    readonly Lists: IGameLists;
} | {
    /** The loading ended with an error. */
    readonly Kind: "LoadingFailed";

    /** The version of the game. */
    readonly GameVersion: string;

    /** The text of the error for the error log. */
    readonly Error: string;
};