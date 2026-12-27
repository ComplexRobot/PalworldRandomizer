import type { GameFileName } from "./GameFileName.js";
import type { IGameFile } from "./IGameFile.js";

/** What keeps the two game files from one session to the next. */
export interface IGameFileKeeper {
    /** The file that Keep got last for the name, maybe in an earlier session, or null when none is kept. */
    ReadKept(name: GameFileName): Promise<IGameFile | null>;

    /**
     * Keeps the file for the next session in the place of the one before, or keeps none for null. Settles with whether
     * the next session finds the file.
     */
    Keep(name: GameFileName, file: IGameFile | null): Promise<boolean>;
}