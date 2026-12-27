import type { GameDataState } from "../Host/GameDataState.js";

/** A test of the files in the boxes, and the loading that follows it. */
export interface IFileTest {
    /** How far it is, or null until the host tells its first state. */
    readonly State: GameDataState | null;

    /** Whether the user caused it, and not the start of the app. */
    readonly IsAsked: boolean;

    /** Whether the user chose a file for it from which no game data was loaded yet. */
    readonly HasNewFile: boolean;

    /** The version of the game at the last loading before it, or empty when nothing was ever loaded. */
    readonly LastVersion: string;
}