import type { IGameDataCalls } from "../Renderer/IGameDataCalls.js";
import type { IGameFile } from "../UI/Host/IGameFile.js";
import { PathOf } from "./GamePath.ts";
import type { IAppProgram } from "./IAppProgram.js";

/** The requests for the game data as lines to the app's program, which PageRequest.cs of the desktop project reads. */
export class ProgramCalls implements IGameDataCalls<string> {
    /** The running program. */
    private readonly _program: Pick<IAppProgram, "Write">;

    /** Takes the running program. */
    public constructor(program: Pick<IAppProgram, "Write">) {
        this._program = program;
    }

    /** Gives the path of the file, which the program opens itself. */
    public Open(file: IGameFile): Promise<string> {
        return Promise.resolve(PathOf(file));
    }

    /** Asks the program to test the files at the paths and to load the game data from them. */
    public Load(...[request, gameVersion, paths]: Parameters<IGameDataCalls<string>["Load"]>): Promise<void> {
        return this._program.Write(JSON.stringify({
            Kind: "Load", Request: request, SavedGameVersion: gameVersion, Archive: paths.Archive,
            Mappings: paths.Mappings,
        }));
    }

    /** Asks the program to end the work on the request. */
    public Stop(request: number): Promise<void> {
        return this._program.Write(JSON.stringify({ Kind: "Stop", Request: request }));
    }
}