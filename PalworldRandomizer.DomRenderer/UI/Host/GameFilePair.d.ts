import type { GameFileName } from "./GameFileName.js";
import type { IGameFile } from "./IGameFile.js";

/** The two game files, each by its name. */
export type GameFilePair = Readonly<Record<GameFileName, IGameFile>>;