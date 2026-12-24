import { appLocalDataDir, join } from "@tauri-apps/api/path";
import { exists, mkdir, readDir, readFile, remove, stat, writeFile } from "@tauri-apps/plugin-fs";
import { AppDataPlace } from "./AppDataPlace.ts";
import { FullDiskError } from "./FullDiskError.ts";
import type { IDataFolder } from "./IDataFolder.js";
import { IsSystemError } from "./IsSystemError.ts";

/** The errors of the system for a full disk, on Linux and macOS and on Windows. */
const _fullDisk: readonly number[] = [28, 112];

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

        const entries = await readDir(path, AppDataPlace);
        return entries.filter(entry => entry.isDirectory).map(entry => entry.name);
    }

    /** Whether the path names a file or a folder. */
    public Holds(path: string): Promise<boolean> {
        return exists(path, AppDataPlace);
    }

    /** The milliseconds since the file or the folder changed. Throws when the system does not tell the time. */
    public async Age(path: string): Promise<number> {
        const { mtime: changed } = await stat(path, AppDataPlace);

        if (changed === null) {
            throw new Error(`The system does not tell when ${path} changed.`);
        }

        return Date.now() - changed.getTime();
    }

    /** What the file holds. */
    public Read(path: string): Promise<Uint8Array> {
        return readFile(path, AppDataPlace);
    }

    /**
     * Writes the file, in place of one that exists, and makes the folders above it that are missing. Throws a
     * FullDiskError when the disk is full.
     */
    public async Write(path: string, data: Uint8Array): Promise<void> {
        try {
            await mkdir(path.slice(0, path.lastIndexOf("/")), { ...AppDataPlace, recursive: true });
            await writeFile(path, data, AppDataPlace);
        } catch (error: unknown) {
            throw IsSystemError(error, _fullDisk) ? new FullDiskError(error) : error;
        }
    }

    /** Removes the folder with everything in it. */
    public async Remove(path: string): Promise<void> {
        await remove(path, { ...AppDataPlace, recursive: true });
    }
}