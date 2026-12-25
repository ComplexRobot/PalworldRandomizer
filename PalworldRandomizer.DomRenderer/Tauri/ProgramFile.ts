import type { IDataFolder } from "./IDataFolder.js";
import type { IProgramFile } from "./IProgramFile.js";

/** The file of the page with the path of the program in the app's data folder and the number of its pieces. */
const _place = "Program.txt";

/**
 * The app's program in the app's data folder. The build names its folder after its content, so that an old and a new
 * version of the app run side by side.
 */
export class ProgramFile implements IProgramFile {
    /** The app's data folder. */
    private readonly _data: IDataFolder;

    /** Loads the file of the page. */
    private readonly _load: (name: string) => Promise<Response>;

    /** Takes each error that stops nothing. */
    private readonly _logError: (error: unknown) => void;

    /** Takes the app's data folder, what loads a file of the page and what logs an error. */
    public constructor(data: IDataFolder, load: (name: string) => Promise<Response>,
        logError: (error: unknown) => void) {
        this._data = data;
        this._load = load;
        this._logError = logError;
    }

    /** Writes the file when it is missing, and returns the files of other versions, which lie in folders beside it. */
    public async Provide(): Promise<readonly string[]> {
        const [path, count] = await this.Place();

        if (!await this._data.Holds(path)) {
            await this.Save(path, count);
        }

        const [root = "", , name = ""] = path.split("/");
        const files = (await this._data.FoldersIn(root)).map(version => `${root}/${version}/${name}`);
        return Promise.all(files.filter(file => file !== path).map(file => this._data.Locate(file)));
    }

    /** Removes the folder of the file with everything in it, also what a failed write left there. */
    public async Remove(): Promise<void> {
        try {
            const [path] = await this.Place();
            const folder = path.slice(0, path.lastIndexOf("/"));

            if (await this._data.Holds(folder)) {
                await this._data.Remove(folder);
            }
        } catch (error: unknown) {
            this._logError(error);
        }
    }

    /** The path of the file in the app's data folder and the number of its pieces, as the build wrote them. */
    private async Place(): Promise<readonly [string, number]> {
        const [path = "", count = ""] = (await (await this._load(_place)).text()).trim().split(" ");
        return [path, Number(count)];
    }

    /**
     * Writes the file piece by piece under another name and gives it its own once it is complete. Windows refuses that
     * when another copy of the app already runs the program from there, and then that file serves both.
     */
    private async Save(path: string, count: number): Promise<void> {
        const draft = `${path}.${crypto.randomUUID()}`;

        for (const index of Array.from({ length: count }).keys()) {
            const piece = await this._load(`Program${String(index)}.bin`);
            await this._data.Append(draft, new Uint8Array(await piece.arrayBuffer()));
        }

        try {
            await this._data.Move(draft, path);
        } catch (error: unknown) {
            if (!await this._data.Holds(path)) {
                throw error;
            }

            await this._data.Remove(draft).catch(this._logError);
        }
    }
}