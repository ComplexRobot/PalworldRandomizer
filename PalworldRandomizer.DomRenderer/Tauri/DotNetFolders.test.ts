import Assert from "node:assert/strict";
import { test } from "node:test";
import { CollectErrors } from "../RendererTests/CollectErrors.ts";
import { DotNetFolders } from "./DotNetFolders.ts";
import { FullDiskError } from "./FullDiskError.ts";
import type { IDataFolder } from "./IDataFolder.js";
import type { IDotNetFile } from "./IDotNetFile.js";

/** The folder that holds the installations. */
const _root = "DotNet/11.0";

/** The milliseconds of a minute. */
const _minute = 60_000;

/** What an empty file holds. */
function NoData(): Uint8Array {
    return new Uint8Array();
}

/** Two files of .NET. */
const _files: readonly IDotNetFile[] = ["dotnet", "shared/11.0.2/.version"]
    .map(path => ({ Path: path, Data: new TextEncoder().encode(path) }));

/** A data folder in memory. */
class MemoryFolder implements IDataFolder {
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
        files.forEach(file => this.Files.set(file, NoData()));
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

    /** Whether the path names a file. */
    public Holds(path: string): Promise<boolean> {
        return Promise.resolve(this.Files.has(path));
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

    /** Removes the files in the folder, or fails when no folder can be removed. */
    public Remove(path: string): Promise<void> {
        if (this.KeepsFolders) {
            return Promise.reject(new Error(`kept ${path}`));
        }

        [...this.Files.keys()].filter(file => file.startsWith(`${path}/`)).forEach(file => this.Files.delete(file));
        return Promise.resolve();
    }
}

/** The folders of .NET in the data folder, of which the test expects no error unless it takes them. */
function NewFolders(data: IDataFolder, logError: (error: unknown) => void = Assert.ifError): DotNetFolders {
    return new DotNetFolders(data, logError);
}

await test("a saved .NET is complete, for this start and a later one", async () => {
    const data = new MemoryFolder();
    const installed = await NewFolders(data).Add(_files);
    Assert.match(installed.Path, /^\/data\/DotNet\/11\.0\/[^/]+$/);
    Assert.equal(installed.Mark, `${installed.Path}/complete.txt`);
    Assert.deepEqual(await NewFolders(data).Complete(), [installed]);
    Assert.ok(data.Files.has(`${installed.Folder}/shared/11.0.2/.version`));
    Assert.equal(await NewFolders(data).DamageOf(installed), null);
});

await test("a missing, empty or changed file of a .NET, also the list of its files, is named with why", async () => {
    for (const file of ["dotnet", "shared/11.0.2/.version", "complete.txt"]) {
        for (const left of [undefined, NoData(), new Uint8Array(6)]) {
            const data = new MemoryFolder();
            const folders = NewFolders(data);
            const installed = await folders.Add(_files);
            data.Files.delete(`${installed.Folder}/${file}`);

            if (left !== undefined) {
                data.Files.set(`${installed.Folder}/${file}`, left);
            }

            const [damage] = (await folders.DamageOf(installed))?.split("\n") ?? [];
            Assert.equal(damage, left === undefined
                ? `${file} cannot be read: Error: No file ${installed.Folder}/${file}` : `${file} changed.`);
        }
    }
});

await test("a file that the app did not save does not make a .NET damaged", async () => {
    const data = new MemoryFolder();
    const installed = await NewFolders(data).Add(_files);
    data.Files.set(`${installed.Folder}/notes.txt`, NoData());
    Assert.equal(await NewFolders(data).DamageOf(installed), null);
});

await test("two apps that save at the same time each get a complete folder", async () => {
    const data = new MemoryFolder();
    const installed = await Promise.all([NewFolders(data).Add(_files), NewFolders(data).Add(_files)]);
    Assert.equal(new Set(installed.map(dotNet => dotNet.Folder)).size, 2);
    Assert.deepEqual(new Set(await NewFolders(data).Complete()), new Set(installed));
});

await test("a full disk is told as such, and nothing of the installation stays", async () => {
    for (const room of [0, 1, 2]) {
        const data = new MemoryFolder([], 0, room, new FullDiskError("planted"));
        await Assert.rejects(NewFolders(data).Add(_files), { Reason: "FullDisk" });
        Assert.equal(data.Files.size, 0);
    }
});

await test("another error of the disk is told as files that were not saved", async () => {
    const data = new MemoryFolder([], 0, 1);
    await Assert.rejects(NewFolders(data).Add(_files), { Reason: "NotSaved" });
});

await test("the remains of an app that ended while it saved count as no .NET", async () => {
    const data = new MemoryFolder([`${_root}/ended/dotnet`]);
    Assert.deepEqual(await NewFolders(data).Complete(), []);
});

await test("a new installation removes old remains, but not the files that another app may be saving", async () => {
    const remains = `${_root}/ended/dotnet`;
    const complete = [`${_root}/whole/dotnet`, `${_root}/whole/complete.txt`];
    const recent = new MemoryFolder([remains, ...complete], _minute);
    await NewFolders(recent).Add(_files);
    Assert.ok(recent.Files.has(remains));
    const old = new MemoryFolder([remains, ...complete], 61 * _minute);
    await NewFolders(old).Add(_files);
    Assert.equal(old.Files.has(remains), false);
    Assert.ok(complete.every(file => old.Files.has(file)));
});

await test("remains that cannot be removed are logged, and the installation goes on", async () => {
    const data = new MemoryFolder([`${_root}/ended/dotnet`], 61 * _minute);
    data.KeepsFolders = true;
    const errors = CollectErrors();
    const folders = NewFolders(data, errors.Log);
    const installed = await folders.Add(_files);
    Assert.deepEqual(await folders.Complete(), [installed]);
    Assert.deepEqual(errors.Texts, [`Error: kept ${_root}/ended`]);
});

await test("a failed installation tells why it failed, also when its folder cannot be removed", async () => {
    const data = new MemoryFolder([], 0, 1, new FullDiskError("planted"));
    data.KeepsFolders = true;
    const errors = CollectErrors();
    const folders = NewFolders(data, errors.Log);
    await Assert.rejects(folders.Add(_files), { Reason: "FullDisk" });
    Assert.equal(errors.Texts.length, 1);
    Assert.match(errors.Texts[0] ?? "", /^Error: kept DotNet/);
});

/** The files of a complete .NET of the version in the folder. */
function Complete(folder: string, version: string): readonly string[] {
    return ["complete.txt", `shared/Microsoft.NETCore.App/${version}/.version`]
        .map(file => `${_root}/${folder}/${file}`);
}

await test("the newest patch comes first, and the numbers of its version count", async () => {
    const files = [...Complete("a", "11.0.9"), ...Complete("b", "11.0.10"), ...Complete("c", "11.0.1")];
    const folders = NewFolders(new MemoryFolder(files));
    Assert.deepEqual((await folders.Complete()).map(installed => [installed.Path, installed.Version]),
        [["b", "11.0.10"], ["a", "11.0.9"], ["c", "11.0.1"]].map(([name, version]) =>
            [`/data/${_root}/${name ?? ""}`, version]));
    Assert.equal(await folders.Lacks("11.0.11"), true);
    Assert.equal(await folders.Lacks("11.0.10"), false);
    Assert.equal(await folders.Lacks("11.0.9"), false);
});

await test("a .NET whose folder cannot be read comes last with the reason and counts as no patch", async () => {
    const data = new MemoryFolder([...Complete("a", "11.0.9"), ...Complete("b", "11.0.1")]);
    data.Unreadable = `${_root}/a/shared/Microsoft.NETCore.App`;
    const folders = NewFolders(data);
    const installed = await folders.Complete();
    Assert.deepEqual(installed.map(dotNet => [dotNet.Folder, dotNet.Version, dotNet.Fault?.split("\n")[0]]),
        [[`${_root}/b`, "11.0.1", undefined], [`${_root}/a`, "", `Error: planted for ${data.Unreadable}`]]);
    Assert.equal(await folders.Lacks("11.0.9"), true);
});

await test("an installation into a folder that cannot be read is told as files that were not saved", async () => {
    const data = new MemoryFolder();
    data.Unreadable = _root;
    await Assert.rejects(NewFolders(data).Complete(), /planted/);
    await Assert.rejects(NewFolders(data).Add(_files), { Reason: "NotSaved" });
});

await test("a look for a newer patch counts for a day", async () => {
    const hour = 3_600_000;
    Assert.equal(await NewFolders(new MemoryFolder()).LookedToday(), false);

    for (const [age, expected] of [[0, true], [23 * hour, true], [25 * hour, false], [-hour, false]] as const) {
        const folders = NewFolders(new MemoryFolder([], age));
        await folders.NoteLook();
        Assert.equal(await folders.LookedToday(), expected);
        Assert.deepEqual(await folders.Complete(), []);
    }
});