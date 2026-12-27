import { ErrorMessage } from "../Renderer/ErrorMessage.ts";
import type { IGameDataCalls } from "../Renderer/IGameDataCalls.js";
import type { GameFileName } from "../UI/Host/GameFileName.js";
import type { IGameFile } from "../UI/Host/IGameFile.js";
import { OwnFile } from "./BrowserFile.ts";
import type { IGameDataExports } from "./IGameDataExports.js";
import { WatchAnswers } from "./WatchAnswers.ts";

/** The number of no request. .NET only answers when it is to end the work on it. */
const _noRequest = -1;

/** The text of the error of a .NET that gives no more answers, with the error of the last question that failed. */
function SilenceText(lastError: unknown): string {
    const text = ".NET does not answer any more.";
    return lastError === null ? text : `${text} Its last error: ${ErrorMessage(lastError)}`;
}

/** The calls with which the page asks its .NET to work on the files that the user chose in the browser. */
export class GameDataCalls implements IGameDataCalls<File> {
    /** The functions of .NET, which throw once .NET has ended. */
    private readonly _exports: IGameDataExports;

    /** Takes the error when .NET gives no more answers. */
    private readonly _end: (error: Error) => void;

    /** Keeps the functions of .NET, and what takes the error when .NET gives no more answers during its work. */
    public constructor(exports: IGameDataExports, end: (error: Error) => void) {
        this._exports = exports;
        this._end = end;
    }

    /** The file with its present contents. Fails when the browser does not give it any more. */
    public async Open(file: IGameFile): Promise<File> {
        return OwnFile(file).Open();
    }

    /**
     * Has .NET test the files and load the game data. Settles once .NET has let go of the files. A .NET without memory
     * can stop its work without a word, so the page asks it for an answer all the while.
     */
    public async Load(request: number, savedGameVersion: string,
        files: Readonly<Record<GameFileName, File>>): Promise<void> {
        const endWatch = WatchAnswers(() => this.Stop(_noRequest), lastError => {
            this._end(new Error(SilenceText(lastError)));
        });

        try {
            await this._exports.Load(request, savedGameVersion, files);
        } finally {
            endWatch();
        }
    }

    /** Has .NET end the work on the request. */
    public async Stop(request: number): Promise<void> {
        await this._exports.Stop(request);
    }
}