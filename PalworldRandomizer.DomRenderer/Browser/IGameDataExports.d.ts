import type { GameFileName } from "../UI/Host/GameFileName.js";

/** The functions of .NET for the game files, as GameDataCalls.cs of the browser project exports them to the page. */
export interface IGameDataExports {
    /**
     * Has .NET hand each state of a request to the first function from now on, as a JSON text, and each text for the
     * error log to the second one.
     */
    Listen(tell: (state: string) => void, log: (text: string) => void): Promise<void>;

    /**
     * Has .NET end the work on the request before, test both files and load the game data from them. Settles once .NET
     * has let go of the files.
     */
    Load(request: number, savedGameVersion: string, files: Readonly<Record<GameFileName, File>>): Promise<void>;

    /** Has .NET end the work on the request with the number. */
    Stop(request: number): Promise<void>;
}