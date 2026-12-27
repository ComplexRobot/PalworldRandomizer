import type { GameDataState } from "./GameDataState.js";
import type { GameFilePair } from "./GameFilePair.js";

/** The test of the game files and the loading of their data by .NET. */
export interface IGameData {
    /**
     * Tests the files and loads the game data from them when both pass. The saved game version is that of the last
     * loading, or empty before the first one. The callback gets each state, maybe during the call, until a new call or
     * the returned function ends the request.
     */
    Load(files: GameFilePair, savedGameVersion: string, changed: (state: GameDataState) => void): () => void;
}