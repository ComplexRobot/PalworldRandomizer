import type { GameFileName } from "../Host/GameFileName.js";
import type { IGameFile } from "../Host/IGameFile.js";
import type { IGameFiles } from "../Host/IGameFiles.js";

/** The files that the host keeps from one session to the next. An error of the host counts as a file that it lacks. */
export class KeptFiles {
    /** Keeps the files. */
    private readonly _host: Pick<IGameFiles, "ReadKept" | "Keep">;

    /** Logs an error of the host. */
    private readonly _log: (error: unknown) => void;

    /** The last answer of the host for each file, after which the next file of the name goes to it. */
    private readonly _answers: Record<GameFileName, Promise<boolean>> = {
        Archive: Promise.resolve(true),
        Mappings: Promise.resolve(true),
    };

    /** Keeps the host and the log. */
    public constructor(host: Pick<IGameFiles, "ReadKept" | "Keep">, log: (error: unknown) => void) {
        this._host = host;
        this._log = log;
    }

    /** The kept file of the name, or null when the host has none. */
    public async Read(name: GameFileName): Promise<IGameFile | null> {
        try {
            return await this._host.ReadKept(name);
        } catch (error: unknown) {
            this._log(error);
            return null;
        }
    }

    /** Keeps the file, or none for null, after those of the name before it. Tells whether the next start finds it. */
    public Keep(name: GameFileName, file: IGameFile | null): Promise<boolean> {
        this._answers[name] = this._answers[name].then(() => this._host.Keep(name, file)).catch((error: unknown) => {
            this._log(error);
            return false;
        });
        return this._answers[name];
    }
}