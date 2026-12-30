import type { GameFileName } from "../../../PalworldRandomizer.DomRenderer/UI/Host/GameFileName.js";

/** The paths of the files that the browser remembers from the visit before, by the names of the game files. */
export type KeptFiles = Readonly<Partial<Record<GameFileName, string>>>;