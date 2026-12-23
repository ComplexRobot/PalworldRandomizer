import Assert from "node:assert/strict";
import { test } from "node:test";
import { DotNetFolders } from "./DotNetFolders.ts";
import type { IDataFolder } from "./IDataFolder.js";
import type { IDotNetFile } from "./IDotNetFile.js";

/** The folder that holds the installations. */
const _root = "DotNet/11.0";

/** Two files of .NET. */
const _files: readonly IDotNetFile[] = ["dotnet", "shared/11.0.2/.version"]
    .map(path => ({ Path: path, Data: new TextEncoder().encode(path) }));

/** A data folder in memory. */
class MemoryFolder implements IDataFolder {
    /** The paths of the files. */
    public readonly Files = new Set<string>();

    /** The milliseconds since every file and folder changed. */
    private readonly _age: number;

    /** The error of each write once the folder holds as many files as it has room for. */
    private readonly _error: string;

    /** The number of files for which it has room. */
    private readonly _room: number;

    /** Holds the files at first. */
    public constructor(files: readonly string[] = [], age = 0, room = Infinity, error = "") {
        files.forEach(file => this.Files.add(file));
        this._age = age;
        this._room = room;
        this._error = error;
    }

    /** The path below a made-up folder. */
    public Locate(path: string): Promise<string> {
        return Promise.resolve(`/data/${path}`);
    }

    /** The names of the folders that hold a file at any depth. */
    public FoldersIn(path: string): Promise<readonly string[]> {
        const inside = [...this.Files].filter(file => file.startsWith(`${path}/`));
        return Promise.resolve([...new Set(inside.map(file => file.slice(path.length + 1).split("/")[0] ?? ""))]);
    }

    /** Whether the path names a file. */
    public Holds(path: string): Promise<boolean> {
        return Promise.resolve(this.Files.has(path));
    }

    /** The age that all files and folders have. */
    public Age(): Promise<number> {
        return Promise.resolve(this._age);
    }

    /** Adds the file, or fails without room. */
    public Write(path: string): Promise<void> {
        if (this.Files.size >= this._room) {
            return Promise.reject(new Error(this._error));
        }

        this.Files.add(path);
        return Promise.resolve();
    }

    /** Removes the files in the folder. */
    public Remove(path: string): Promise<void> {
        [...this.Files].filter(file => file.startsWith(`${path}/`)).forEach(file => this.Files.delete(file));
        return Promise.resolve();
    }
}

await test("a saved .NET is complete, for this start and a later one", async () => {
    const data = new MemoryFolder();
    const folder = await new DotNetFolders(data).Add(_files);
    Assert.match(folder, /^\/data\/DotNet\/11\.0\/[^/]+$/);
    Assert.deepEqual(await new DotNetFolders(data).Complete(), [folder]);
    Assert.ok(data.Files.has(`${folder.slice("/data/".length)}/shared/11.0.2/.version`));
});

await test("two apps that save at the same time each get a complete folder", async () => {
    const data = new MemoryFolder();
    const folders = await Promise.all([new DotNetFolders(data).Add(_files), new DotNetFolders(data).Add(_files)]);
    Assert.equal(new Set(folders).size, 2);
    Assert.deepEqual(new Set(await new DotNetFolders(data).Complete()), new Set(folders));
});

await test("a full disk is told as such on each system, and nothing of the installation stays", async () => {
    for (const room of [0, 1, 2]) {
        for (const error of ["No space left on device (os error 28)", "Es ist zu wenig Speicherplatz (os error 112)"]) {
            const data = new MemoryFolder([], 0, room, error);
            await Assert.rejects(new DotNetFolders(data).Add(_files), { Reason: "FullDisk" });
            Assert.equal(data.Files.size, 0);
        }
    }
});

await test("another error of the disk is told as files that were not saved", async () => {
    const data = new MemoryFolder([], 0, 1, "Permission denied (os error 13)");
    await Assert.rejects(new DotNetFolders(data).Add(_files), { Reason: "NotSaved" });
});

await test("the remains of an app that ended while it saved count as no .NET", async () => {
    const data = new MemoryFolder([`${_root}/ended/dotnet`]);
    Assert.deepEqual(await new DotNetFolders(data).Complete(), []);
});

await test("a new installation removes old remains, but not the files that another app may be saving", async () => {
    const remains = `${_root}/ended/dotnet`;
    const complete = [`${_root}/whole/dotnet`, `${_root}/whole/complete.txt`];
    const minute = 60_000;
    const recent = new MemoryFolder([remains, ...complete], minute);
    await new DotNetFolders(recent).Add(_files);
    Assert.ok(recent.Files.has(remains));
    const old = new MemoryFolder([remains, ...complete], 61 * minute);
    await new DotNetFolders(old).Add(_files);
    Assert.equal(old.Files.has(remains), false);
    Assert.ok(complete.every(file => old.Files.has(file)));
});

/** The files of a complete .NET of the version in the folder. */
function Complete(folder: string, version: string): readonly string[] {
    return ["complete.txt", `shared/Microsoft.NETCore.App/${version}/.version`]
        .map(file => `${_root}/${folder}/${file}`);
}

await test("the newest patch comes first, and the numbers of its version count", async () => {
    const files = [...Complete("a", "11.0.9"), ...Complete("b", "11.0.10"), ...Complete("c", "11.0.1")];
    const folders = new DotNetFolders(new MemoryFolder(files));
    Assert.deepEqual(await folders.Complete(), ["b", "a", "c"].map(name => `/data/${_root}/${name}`));
    Assert.equal(await folders.Lacks("11.0.11"), true);
    Assert.equal(await folders.Lacks("11.0.10"), false);
    Assert.equal(await folders.Lacks("11.0.9"), false);
});

await test("a look for a newer patch counts for a day", async () => {
    const hour = 3_600_000;
    Assert.equal(await new DotNetFolders(new MemoryFolder()).LookedToday(), false);

    for (const [age, expected] of [[0, true], [23 * hour, true], [25 * hour, false], [-hour, false]] as const) {
        const folders = new DotNetFolders(new MemoryFolder([], age));
        await folders.NoteLook();
        Assert.equal(await folders.LookedToday(), expected);
        Assert.deepEqual(await folders.Complete(), []);
    }
});