import { CompareVersions } from "./CompareVersions.ts";
import { DotNetSetupError } from "./DotNetSetupError.ts";
import { DotNetVersion } from "./DotNetVersion.ts";
import type { IDataFolder } from "./IDataFolder.js";
import type { IDotNetFile } from "./IDotNetFile.js";
import type { IDotNetFolders } from "./IDotNetFolders.js";

/** The folder that holds the folders with the version of .NET for which the app is built. */
const _root = `DotNet/${DotNetVersion}`;

/** The name of the file that the app adds to a folder once every file of .NET is in it. */
const _mark = "complete.txt";

/** The folder in a .NET that holds a folder for each of its runtimes, with the version as its name. */
const _runtimes = "shared/Microsoft.NETCore.App";

/** The file whose time tells when the app last looked for a newer patch. */
const _look = `${_root}/last-look.txt`;

/** The milliseconds of a day. */
const _day = 86_400_000;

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

    /** The whole paths of the folders with a complete .NET, the newest patch first. */
    public async Complete(): Promise<readonly string[]> {
        const folders = await this.FoldersWhere(true);
        const versions = await Promise.all(folders.map(async folder => ({
            Path: await this._data.Locate(folder),
            Version: await this.VersionIn(folder),
        })));
        return versions.toSorted((first, second) => CompareVersions(second.Version, first.Version))
            .map(version => version.Path);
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
            throw new DotNetSetupError(_fullDisk.test(String(error)) ? "FullDisk" : "NotSaved", error);
        }

        return this._data.Locate(folder);
    }

    /** Whether the version is a newer patch than each complete .NET. */
    public async Lacks(version: string): Promise<boolean> {
        const folders = await this.FoldersWhere(true);
        const versions = await Promise.all(folders.map(folder => this.VersionIn(folder)));
        return versions.every(present => CompareVersions(present, version) < 0);
    }

    /** Whether the app noted within the last day that it looked for a newer patch. A time to come does not count. */
    public async LookedToday(): Promise<boolean> {
        const age = await this._data.Holds(_look) ? await this._data.Age(_look) : _day;
        return age >= 0 && age < _day;
    }

    /** Notes that the app looked for a newer patch now. */
    public async NoteLook(): Promise<void> {
        const text = "The app looked for a newer .NET at the time of this file.\n";
        await this._data.Write(_look, new TextEncoder().encode(text));
    }

    /** The version of the .NET in the folder, or an empty text when it holds no runtime. */
    private async VersionIn(folder: string): Promise<string> {
        const versions = await this._data.FoldersIn(`${folder}/${_runtimes}`);
        return versions.toSorted(CompareVersions).at(-1) ?? "";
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