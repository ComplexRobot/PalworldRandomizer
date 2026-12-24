import { appLocalDataDir, join } from "@tauri-apps/api/path";
import {
    BaseDirectory, exists, type ExistsOptions, mkdir, readDir, readFile, remove, stat, writeFile,
} from "@tauri-apps/plugin-fs";
import type { IDataFolder } from "./IDataFolder.js";

/** The option of Tauri's functions that has them read a path from the app's data folder. */
const _place: Readonly<ExistsOptions> = { baseDir: BaseDirectory.AppLocalData };

/** The app's own data folder of the user, through Tauri. The capability of the page allows the folder DotNet in it. */
export class DataFolder implements IDataFolder {
    /** The whole path on the computer, as the system writes it. */
    public async Locate(path: string): Promise<string> {
        return join(await appLocalDataDir(), path);
    }

    /** The names of the folders in the folder, none when it does not exist. */
    public async FoldersIn(path: string): Promise<readonly string[]> {
        if (!await this.Holds(path)) {
            return [];
        }

        const entries = await readDir(path, _place);
        return entries.filter(entry => entry.isDirectory).map(entry => entry.name);
    }

    /** Whether the path names a file or a folder. */
    public Holds(path: string): Promise<boolean> {
        return exists(path, _place);
    }

    /** The milliseconds since the file or the folder changed. */
    public async Age(path: string): Promise<number> {
        const { mtime: changed } = await stat(path, _place);

        if (changed === null) {
            throw new Error(`The system does not tell when ${path} changed.`);
        }

        return Date.now() - changed.getTime();
    }

    /** What the file holds. */
    public Read(path: string): Promise<Uint8Array> {
        return readFile(path, _place);
    }

    /** Writes the file, in place of one that exists, and makes the folders above it that are missing. */
    public async Write(path: string, data: Uint8Array): Promise<void> {
        await mkdir(path.slice(0, path.lastIndexOf("/")), { ..._place, recursive: true });
        await writeFile(path, data, _place);
    }

    /** Removes the folder with everything in it. */
    public async Remove(path: string): Promise<void> {
        await remove(path, { ..._place, recursive: true });
    }
}