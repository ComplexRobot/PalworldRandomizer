import { ErrorText } from "../Renderer/ErrorText.ts";
import { CompareVersions } from "./CompareVersions.ts";
import { DotNetSetupError } from "./DotNetSetupError.ts";
import { DotNetVersion } from "./DotNetVersion.ts";
import { FullDiskError } from "./FullDiskError.ts";
import { HashOf } from "./HashOf.ts";
import type { IDataFolder } from "./IDataFolder.js";
import type { IDotNetFile } from "./IDotNetFile.js";
import type { IDotNetFolders } from "./IDotNetFolders.js";
import type { IInstalledDotNet } from "./IInstalledDotNet.js";

/** The folder that holds the folders with the version of .NET for which the app is built. */
const _root = `DotNet/${DotNetVersion}`;

/**
 * The name of the file that the app adds to a folder once every file of .NET is in it. It lists the files, each on a
 * line with its hash and its path.
 */
const _mark = "complete.txt";

/** What stands between the hash and the path in a line of that list. */
const _separator = " ";

/** The folder in a .NET that holds a folder for each of its runtimes, with the version as its name. */
const _runtimes = "shared/Microsoft.NETCore.App";

/** The file whose time tells when the app last looked for a newer patch. */
const _look = `${_root}/last-look.txt`;

/** The milliseconds of a day. */
const _day = 86_400_000;

/** The milliseconds after which the app takes an incomplete folder for the remains of an app that was ended. */
const _remainsAge = 3_600_000;

/** The line of the file in the list of the files. */
async function LineOf(file: IDotNetFile): Promise<string> {
    return `${await HashOf(file.Data)}${_separator}${file.Path}`;
}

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

    /** Takes each error that stops nothing. */
    private readonly _logError: (error: unknown) => void;

    /** Keeps the folders in the app's data folder, and hands logError why a folder that nothing needs stays. */
    public constructor(data: IDataFolder, logError: (error: unknown) => void) {
        this._data = data;
        this._logError = logError;
    }

    /**
     * Each .NET that the app saved to its end, the newest patch first. One whose folder cannot be read has a fault and
     * comes last. Throws when the folder around them cannot be read.
     */
    public async Complete(): Promise<readonly IInstalledDotNet[]> {
        const folders = await this.FoldersWhere(true);
        const installed = await Promise.all(folders.map(folder => this.InstalledIn(folder)));
        return installed.toSorted((first, second) => CompareVersions(second.Version, first.Version));
    }

    /** Saves the files in a new folder. Throws a DotNetSetupError when that fails, and removes the folder then. */
    public async Add(files: readonly IDotNetFile[]): Promise<IInstalledDotNet> {
        const folder = `${_root}/${crypto.randomUUID()}`;

        try {
            await this.RemoveRemains();

            const lines: string[] = [];

            for (const file of files) {
                const [line] = await Promise.all([LineOf(file), this._data.Write(`${folder}/${file.Path}`, file.Data)]);
                lines.push(line);
            }

            await this._data.Write(MarkIn(folder), new TextEncoder().encode(lines.join("\n")));
        } catch (error: unknown) {
            await this.TryRemove(folder);
            throw new DotNetSetupError(error instanceof FullDiskError ? "FullDisk" : "NotSaved", error);
        }

        return this.InstalledIn(folder);
    }

    /**
     * The first file of the .NET that is missing, unreadable or other than the app saved it, and why, or null when none
     * is. The list of the files counts as one of them.
     */
    public async DamageOf(dotNet: IInstalledDotNet): Promise<string | null> {
        let file = _mark;

        try {
            const list = new TextDecoder().decode(await this._data.Read(MarkIn(dotNet.Folder)));

            for (const line of list.split("\n")) {
                const start = line.indexOf(_separator) + 1;
                file = start > 0 ? line.slice(start) : _mark;

                if (await LineOf({ Path: file, Data: await this._data.Read(`${dotNet.Folder}/${file}`) }) !== line) {
                    return `${file} changed.`;
                }
            }

            return null;
        } catch (error: unknown) {
            return `${file} cannot be read: ${ErrorText(error)}`;
        }
    }

    /** Whether the version is a newer patch than each complete .NET. */
    public async Lacks(version: string): Promise<boolean> {
        return (await this.Complete()).every(present => CompareVersions(present.Version, version) < 0);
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

    /** The .NET in the folder, with a fault when the folder cannot be read. */
    private async InstalledIn(folder: string): Promise<IInstalledDotNet> {
        const path = await this._data.Locate(folder);
        const mark = await this._data.Locate(MarkIn(folder));

        try {
            return { Folder: folder, Path: path, Mark: mark, Version: await this.VersionIn(folder) };
        } catch (error: unknown) {
            return { Folder: folder, Path: path, Mark: mark, Version: "", Fault: ErrorText(error) };
        }
    }

    /** The version of the .NET in the folder, or an empty text when it holds no runtime. */
    private async VersionIn(folder: string): Promise<string> {
        const versions = await this._data.FoldersIn(`${folder}/${_runtimes}`);
        return versions.toSorted(CompareVersions).at(-1) ?? "";
    }

    /** The folders that have the mark of a complete one, or those that lack it. */
    private async FoldersWhere(isComplete: boolean): Promise<readonly string[]> {
        const names = await this._data.FoldersIn(_root);
        const folders = await Promise.all(names.map(name => `${_root}/${name}`).map(async path =>
            ({ Path: path, IsComplete: await this._data.Holds(MarkIn(path)) })));
        return folders.filter(folder => folder.IsComplete === isComplete).map(folder => folder.Path);
    }

    /** Removes the incomplete folders that no app can still be filling. */
    private async RemoveRemains(): Promise<void> {
        for (const folder of await this.FoldersWhere(false)) {
            if (await this._data.Age(folder) > _remainsAge) {
                await this.TryRemove(folder);
            }
        }
    }

    /** Removes the folder, or logs why it stays. One that stays lacks the mark, so that no start uses it. */
    private async TryRemove(folder: string): Promise<void> {
        try {
            await this._data.Remove(folder);
        } catch (error: unknown) {
            this._logError(error);
        }
    }
}