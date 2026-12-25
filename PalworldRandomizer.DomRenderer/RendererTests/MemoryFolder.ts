import Assert from "node:assert/strict";
import type { IDataFolder } from "../Tauri/IDataFolder.js";

/** A data folder in memory. */
export class MemoryFolder implements IDataFolder {
    /** What each file holds, by its path. */
    public readonly Files = new Map<string, Uint8Array>();

    /** The one folder that cannot be read, or an empty text when all can. */
    public Unreadable = "";

    /** Whether no folder can be removed. */
    public KeepsFolders = false;

    /** The milliseconds since every file and folder changed. */
    private readonly _age: number;

    /** The error of each write once the folder holds as many files as it has room for. */
    private readonly _error: Error;

    /** The number of files for which it has room. */
    private readonly _room: number;

    /** Holds the files at first. */
    public constructor(files: readonly string[] = [], age = 0, room = Infinity, error = new Error("planted")) {
        files.forEach(file => this.Files.set(file, new Uint8Array()));
        this._age = age;
        this._room = room;
        this._error = error;
    }

    /** The path below a made-up folder. */
    public Locate(path: string): Promise<string> {
        return Promise.resolve(`/data/${path}`);
    }

    /** The names of the folders that hold a file at any depth. Fails for the folder that cannot be read. */
    public FoldersIn(path: string): Promise<readonly string[]> {
        if (path === this.Unreadable) {
            return Promise.reject(new Error(`planted for ${path}`));
        }

        const inside = [...this.Files.keys()].filter(file => file.startsWith(`${path}/`));
        return Promise.resolve([...new Set(inside.map(file => file.slice(path.length + 1).split("/")[0] ?? ""))]);
    }

    /** Whether the path names a file or a folder with one. */
    public Holds(path: string): Promise<boolean> {
        return Promise.resolve([...this.Files.keys()].some(file => file === path || file.startsWith(`${path}/`)));
    }

    /** The age that all files and folders have. */
    public Age(): Promise<number> {
        return Promise.resolve(this._age);
    }

    /** What the file holds. Fails for one that does not exist. */
    public Read(path: string): Promise<Uint8Array> {
        const data = this.Files.get(path);
        return data === undefined ? Promise.reject(new Error(`No file ${path}`)) : Promise.resolve(data);
    }

    /** Adds the file, or fails without room. */
    public Write(path: string, data: Uint8Array): Promise<void> {
        if (this.Files.size >= this._room) {
            return Promise.reject(this._error);
        }

        this.Files.set(path, data);
        return Promise.resolve();
    }

    /** Adds a file with all pieces. */
    public async WriteProgram(path: string, pieces: readonly (() => Promise<Response>)[]): Promise<void> {
        const blobs = await Promise.all(pieces.map(async load => (await load()).blob()));
        await this.Write(path, new Uint8Array(await new Blob(blobs).arrayBuffer()));
    }

    /** Renames the file. */
    public Move(path: string, target: string): Promise<void> {
        this.Files.set(target, this.Files.get(path) ?? Assert.fail(`No file ${path}`));
        this.Files.delete(path);
        return Promise.resolve();
    }

    /** Removes the file or those in the folder, or fails when no folder can be removed. */
    public Remove(path: string): Promise<void> {
        if (this.KeepsFolders) {
            return Promise.reject(new Error(`kept ${path}`));
        }

        [...this.Files.keys()].filter(file => file === path || file.startsWith(`${path}/`))
            .forEach(file => this.Files.delete(file));
        return Promise.resolve();
    }
}