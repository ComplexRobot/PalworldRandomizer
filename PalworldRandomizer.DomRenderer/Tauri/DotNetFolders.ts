import { DotNetSetupError } from "./DotNetSetupError.ts";
import { DotNetVersion } from "./DotNetVersion.ts";
import type { IDataFolder } from "./IDataFolder.js";
import type { IDotNetFile } from "./IDotNetFile.js";
import type { IDotNetFolders } from "./IDotNetFolders.js";

/** The folder that holds the folders with the version of .NET for which the app is built. */
const _root = `DotNet/${DotNetVersion}`;

/** The name of the file that the app adds to a folder once every file of .NET is in it. */
const _mark = "complete.txt";

/** The milliseconds after which the app takes an incomplete folder for the remains of an app that was ended. */
const _remainsAge = 3_600_000;

/** The error of the system for a full disk, on Linux and macOS and on Windows, as Tauri writes it. */
const _fullDisk = /\(os error (?:28|112)\)/;

/** The path of the file that marks the folder as complete. */
function MarkIn(folder: string): string {
    return `${folder}/${_mark}`;
}

/**
 * The folders in the app's data folder with a .NET that the app installed. Each installation gets a folder of its own,
 * so that two apps that install at the same time do not touch each other's files.
 */
export class DotNetFolders implements IDotNetFolders {
    /** The app's data folder. */
    private readonly _data: IDataFolder;

    /** Keeps the folders in the app's data folder. */
    public constructor(data: IDataFolder) {
        this._data = data;
    }

    /** The whole paths of the folders with a complete .NET. */
    public async Complete(): Promise<readonly string[]> {
        const folders = await this.FoldersWhere(true);
        return Promise.all(folders.map(folder => this._data.Locate(folder)));
    }

    /**
     * Saves the files in a new folder and returns its whole path. Throws a DotNetSetupError when that fails, and
     * removes the folder then.
     */
    public async Add(files: readonly IDotNetFile[]): Promise<string> {
        const folder = `${_root}/${crypto.randomUUID()}`;

        try {
            await this.RemoveRemains();

            for (const file of files) {
                await this._data.Write(`${folder}/${file.Path}`, file.Data);
            }

            await this._data.Write(MarkIn(folder), new TextEncoder().encode("Every file of .NET is in this folder.\n"));
        } catch (error: unknown) {
            await this.TryRemove(folder);
            throw new DotNetSetupError(_fullDisk.test(String(error)) ? "NotSaved" : "FullDisk", error);
        }

        return this._data.Locate(folder);
    }

    /** The folders that have the mark of a complete one, or those that lack it. */
    private async FoldersWhere(isComplete: boolean): Promise<readonly string[]> {
        const matching: string[] = [];

        for (const name of await this._data.FoldersIn(_root)) {
            const folder = `${_root}/${name}`;

            if (await this._data.Holds(MarkIn(folder)) === isComplete) {
                matching.push(folder);
            }
        }

        return matching;
    }

    /** Removes the incomplete folders that no app can still be filling. */
    private async RemoveRemains(): Promise<void> {
        for (const folder of await this.FoldersWhere(false)) {
            if (await this._data.Age(folder) > _remainsAge) {
                await this.TryRemove(folder);
            }
        }
    }

    /** Removes the folder if the system allows it. One that stays lacks the mark, so that no start uses it. */
    private async TryRemove(folder: string): Promise<void> {
        await Promise.allSettled([this._data.Remove(folder)]);
    }
}