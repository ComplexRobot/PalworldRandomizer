import type { GameDataState } from "../UI/Host/GameDataState.js";
import type { GameFilePair } from "../UI/Host/GameFilePair.js";
import type { GameFileState } from "../UI/Host/GameFileState.js";
import type { IGameData } from "../UI/Host/IGameData.js";
import type { DotNetAccess } from "./DotNetAccess.js";
import type { IDotNetListener } from "./IDotNetListener.js";
import type { IGameDataCalls } from "./IGameDataCalls.js";
import { ReadGameDataMessage } from "./ReadGameDataMessage.ts";

/** A request of the UI. */
interface IRequest {
    /** The files. */
    readonly Files: GameFilePair;

    /** The game version of the last loading. */
    readonly SavedGameVersion: string;

    /** Takes each state. */
    readonly Changed: (state: GameDataState) => void;
}

/** A file that the page opened for .NET, or why it could not. */
type Opening<OpenFile> = {
    /** The file as .NET gets it. */
    readonly File: OpenFile;
} | {
    /** The error. */
    readonly Error: unknown;
};

/** Settles with the opened file, or with the error when the page could not open it. */
function ResultOf<OpenFile>(opening: Promise<OpenFile>): Promise<Opening<OpenFile>> {
    return opening.then(file => ({ File: file }), (error: unknown) => ({ Error: error }));
}

/** The state of a file that the page tried to open for .NET, while another one or itself kept it from the test. */
function StateOf(opening: Opening<unknown>): GameFileState {
    return "File" in opening ? "NotTested" : "Unopened";
}

/**
 * The requests of the UI to test the game files and to load the game data from them, of which the newest one alone
 * counts. The host tells whether .NET runs and hands over each message of .NET. The newest request waits for .NET, and
 * goes to it again each time that .NET runs again, also after its last state, because .NET has lost the game data.
 */
export class GameDataRequests<OpenFile> implements IGameData, IDotNetListener<OpenFile> {
    /** Takes each error for a developer. */
    private readonly _logError: (error: unknown) => void;

    /** The calls into .NET while it runs, or the state that tells why it takes none. */
    private _dotNet: DotNetAccess<OpenFile> = "Waiting";

    /** The newest request, or null when the UI has none. */
    private _newest: IRequest | null = null;

    /**
     * The number under which .NET knows the newest request. It changes with each request and each end of one, and when
     * .NET runs or stops, so that nothing that belongs to an earlier number counts any more.
     */
    private _number = 0;

    /** Takes what logs an error. .NET is not running yet. */
    public constructor(logError: (error: unknown) => void) {
        this._logError = logError;
    }

    /**
     * Ends the request before and hands the new one to .NET, now or once .NET runs. The callback gets each state until
     * a new call or the returned function ends the request.
     */
    public Load(files: GameFilePair, savedGameVersion: string,
        changed: (state: GameDataState) => void): () => void {
        this.End();
        const request: IRequest = { Files: files, SavedGameVersion: savedGameVersion, Changed: changed };
        this._newest = request;
        this.Begin(request);
        return () => {
            if (this._newest === request) {
                this.End();
            }
        };
    }

    /**
     * Notes that .NET runs and takes these calls, that it is still to come, or that it cannot run, did not start or
     * ended. Does nothing when the host noted the same before.
     */
    public NoteDotNet(dotNet: DotNetAccess<OpenFile>): void {
        if (dotNet === this._dotNet) {
            return;
        }

        this._dotNet = dotNet;
        this._number++;

        if (this._newest !== null) {
            this.Begin(this._newest);
        }
    }

    /** Hands the state in the message of .NET to the newest request, if it is about that. Logs any error. */
    public Take(message: string): void {
        try {
            const { Request: number, State: state } = ReadGameDataMessage(message);

            if (number === this._number) {
                this._newest?.Changed(state);
            }
        } catch (error: unknown) {
            this._logError(error);
        }
    }

    /** Hands the newest request to .NET, or tells why that has to wait. */
    private Begin(request: IRequest): void {
        if (typeof this._dotNet === "string") {
            request.Changed({ Kind: this._dotNet });
        } else {
            this.HandOver(request, this._dotNet).catch(this._logError);
        }
    }

    /**
     * Opens both files and asks .NET to load the game data from them. Drops the request when it ended meanwhile or
     * .NET stopped, and tells which file the page could not open.
     */
    private async HandOver(request: IRequest, dotNet: IGameDataCalls<OpenFile>): Promise<void> {
        const number = this._number;
        const { Archive: archiveFile, Mappings: mappingsFile } = request.Files;
        const [archive, mappings] = await Promise.all([
            ResultOf(dotNet.Open(archiveFile)), ResultOf(dotNet.Open(mappingsFile)),
        ]);

        if (number !== this._number) {
            return;
        }

        if ("File" in archive && "File" in mappings) {
            const files = { Archive: archive.File, Mappings: mappings.File };
            await dotNet.Load(number, request.SavedGameVersion, files).catch((error: unknown) => {
                this.Fail(number, error);
            });
            return;
        }

        [archive, mappings].forEach(opening => {
            if ("Error" in opening) {
                this._logError(opening.Error);
            }
        });
        request.Changed({
            Kind: "Refused", Archive: StateOf(archive), Mappings: StateOf(mappings), GameVersion: null, Error: null,
        });
    }

    /** Logs why .NET did not take the request with the number, and tells the UI that .NET does not run. */
    private Fail(number: number, error: unknown): void {
        this._logError(error);

        if (number === this._number) {
            this._newest?.Changed({ Kind: "Stopped" });
        }
    }

    /** Ends the newest request, if any. */
    private End(): void {
        if (this._newest !== null && typeof this._dotNet !== "string") {
            this._dotNet.Stop(this._number).catch(this._logError);
        }

        this._newest = null;
        this._number++;
    }
}