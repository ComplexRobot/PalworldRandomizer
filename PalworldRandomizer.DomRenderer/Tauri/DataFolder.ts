import { appLocalDataDir, join } from "@tauri-apps/api/path";
import { exists, mkdir, open, readDir, readFile, remove, rename, stat, writeFile } from "@tauri-apps/plugin-fs";
import { AppDataPlace, AppDataRename } from "./AppDataPlace.ts";
import { FullDiskError } from "./FullDiskError.ts";
import type { IDataFolder } from "./IDataFolder.js";
import { IsSystemError } from "./IsSystemError.ts";

/** The errors of the system for a full disk, on Linux and macOS and on Windows. */
const _fullDisk: readonly number[] = [28, 112];

/** The errors of Windows for a file that another program holds open. */
const _held: readonly number[] = [5, 32];

/** The milliseconds between two tries to rename a file. */
const _pause = 100;

/** The permissions of a program on Linux and macOS: its owner may change it, and everyone may start it. */
const _programMode = 0o755;

/** Makes the folder of the file, and those above it, when they are missing. */
async function MakeFolderOf(path: string): Promise<void> {
    await mkdir(path.slice(0, path.lastIndexOf("/")), { ...AppDataPlace, recursive: true });
}

/**
 * The app's own data folder of the user, through Tauri. The capability of the page allows the folders DotNet and
 * Program in it.
 */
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
            await MakeFolderOf(path);
            await writeFile(path, data, AppDataPlace);
        } catch (error: unknown) {
            throw IsSystemError(error, _fullDisk) ? new FullDiskError(error) : error;
        }
    }

    /** Writes the program, and holds it open meanwhile. The open file itself takes data only as JSON, which is slow. */
    public async WriteProgram(path: string, pieces: readonly (() => Promise<Response>)[]): Promise<void> {
        await MakeFolderOf(path);
        const file = await open(path, { ...AppDataPlace, write: true, createNew: true, mode: _programMode });

        try {
            for (const load of pieces) {
                const piece = new Uint8Array(await (await load()).arrayBuffer());
                await writeFile(path, piece, { ...AppDataPlace, append: true, create: false });
            }
        } finally {
            await file.close();
        }
    }

    /** Renames the file. While a virus scanner or another program holds it, tries again for a minute. */
    public async Move(path: string, target: string, tries = 600): Promise<void> {
        try {
            await rename(path, target, AppDataRename);
        } catch (error: unknown) {
            if (tries === 0 || !IsSystemError(error, _held) || await this.Holds(target)) {
                throw error;
            }

            await new Promise(resolve => {
                setTimeout(resolve, _pause);
            });
            await this.Move(path, target, tries - 1);
        }
    }

    /** Removes the file, or the folder with everything in it. */
    public async Remove(path: string): Promise<void> {
        await remove(path, { ...AppDataPlace, recursive: true });
    }
}