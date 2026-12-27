import type { GameFileName } from "../UI/Host/GameFileName.js";
import type { IGameFile } from "../UI/Host/IGameFile.js";

/** The calls with which the page asks .NET to work on the game files. Each host has its own way to make them. */
export interface IGameDataCalls<OpenFile> {
    /** Prepares the file for .NET, which can take a moment. Fails when the page cannot read the file any more. */
    Open(file: IGameFile): Promise<OpenFile>;

    /**
     * Has .NET end the work on the request before, test both files and load the game data from them when both pass. The
     * saved game version is that of the last loading. Each state that .NET then tells holds the number of the request.
     * Fails when the request does not reach .NET. Can settle at once or as late as the end of the work.
     */
    Load(request: number, savedGameVersion: string, files: Readonly<Record<GameFileName, OpenFile>>): Promise<void>;

    /** Has .NET end the work on the request. .NET ignores the number of a request that it did not get or that ended. */
    Stop(request: number): Promise<void>;
}