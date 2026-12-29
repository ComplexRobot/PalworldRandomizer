import { appLocalDataDir, join } from "@tauri-apps/api/path";
import { exists, mkdir, open, readDir, readFile, remove, stat, writeFile } from "@tauri-apps/plugin-fs";
import { AppDataPlace } from "./AppDataPlace.ts";
import { FullDiskError } from "./FullDiskError.ts";
import type { IDataFolder } from "./IDataFolder.js";
import { IsSystemError } from "./IsSystemError.ts";

/** The errors of the system for a full disk, on Linux and macOS and on Windows. */
const _fullDisk: readonly number[] = [28, 112];

/**
 * The most bytes that go to or from a file in one go. The thread of the window hands them over, and takes no key and no
 * click while it does.
 */
export const PieceSize = 2_097_152;

/** The start of each piece of that many bytes. Data without a byte has one piece too. */
function PieceStarts(size: number): readonly number[] {
    return [...Array.from({ length: Math.max(1, Math.ceil(size / PieceSize)) }).keys()]
        .map(index => index * PieceSize);
}

/** What the file holds, read piece by piece. A file that gets shorter meanwhile gives what is left. */
async function ReadPieces(path: string, size: number): Promise<Uint8Array> {
    const data = new Uint8Array(size);
    const file = await open(path, { ...AppDataPlace, read: true });
    let length = 0;

    try {
        while (length < size) {
            const count = await file.read(data.subarray(length, length + PieceSize));

            if (count === null) {
                break;
            }

            length += count;
        }
    } finally {
        await file.close();
    }

    return data.subarray(0, length);
}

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
    public async Read(path: string): Promise<Uint8Array> {
        const { size } = await stat(path, AppDataPlace);
        return size > PieceSize ? ReadPieces(path, size) : readFile(path, AppDataPlace);
    }

    /**
     * Writes the file, in place of one that exists, and makes the folders above it that are missing. Throws a
     * FullDiskError when the disk is full.
     */
    public async Write(path: string, data: Uint8Array): Promise<void> {
        try {
            await mkdir(path.slice(0, path.lastIndexOf("/")), { ...AppDataPlace, recursive: true });

            for (const start of PieceStarts(data.byteLength)) {
                await writeFile(path, data.subarray(start, start + PieceSize), { ...AppDataPlace, append: start > 0 });
            }
        } catch (error: unknown) {
            throw IsSystemError(error, _fullDisk) ? new FullDiskError(error) : error;
        }
    }

    /** Removes the folder with everything in it. */
    public async Remove(path: string): Promise<void> {
        await remove(path, { ...AppDataPlace, recursive: true });
    }
}