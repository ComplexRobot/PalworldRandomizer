import Assert from "node:assert/strict";
import { test } from "node:test";
import { CollectErrors } from "../RendererTests/CollectErrors.ts";
import { MemoryFolder } from "../RendererTests/MemoryFolder.ts";
import { ProgramFile } from "./ProgramFile.ts";

/** The path of the program in the data folder. */
const _path = "Program/new/App.exe";

/** The program that the host carries. */
const _program = "the program";

/** The file of the program in the data folder, for one copy of the app. */
function NewFile(data: MemoryFolder, logError: (error: unknown) => void = Assert.ifError): ProgramFile {
    const files = new Map([
        ["Program.txt", `${_path} 2\r\n`], ["Program0.bin", _program.slice(0, 5)], ["Program1.bin", _program.slice(5)],
    ]);
    return new ProgramFile(data, name => Promise.resolve(new Response(files.get(name))), logError);
}

/** Fails unless the data folder holds the whole program under its name and nothing else. */
function CheckAlone(data: MemoryFolder): void {
    Assert.deepEqual([...data.Files], [[_path, new TextEncoder().encode(_program)]]);
}

await test("a missing program gets its name once it is complete, and a present one is not written", async context => {
    const data = new MemoryFolder();
    const write = context.mock.method(data, "WriteProgram");
    Assert.deepEqual(await NewFile(data).Provide(), []);
    Assert.deepEqual(await NewFile(data).Provide(), []);
    CheckAlone(data);
    Assert.equal(write.mock.callCount(), 1);
    Assert.notEqual(write.mock.calls[0]?.arguments[0], _path);
});

await test("two copies of the app that write at the same moment both get the program", async context => {
    const data = new MemoryFolder();
    await Promise.all([NewFile(data).Provide(), NewFile(data).Provide()]);
    CheckAlone(data);
    const refusing = new MemoryFolder();
    context.mock.method(refusing, "Move", () => {
        refusing.Files.set(_path, new TextEncoder().encode(_program));
        return Promise.reject(new Error("Access is denied. (os error 5)"));
    });
    await NewFile(refusing).Provide();
    CheckAlone(refusing);
});

await test("a write that fails is told, and the removal takes what it left", async context => {
    const other = "Program/old/App.exe";
    const data = new MemoryFolder([other]);
    context.mock.method(data, "Move", () => Promise.reject(new Error("planted")));
    await Assert.rejects(NewFile(data).Provide(), /planted/);
    Assert.equal(data.Files.size, 2);
    await NewFile(data).Remove();
    await NewFile(data).Remove();
    Assert.deepEqual([...data.Files.keys()], [other]);
});

await test("another version is named as unneeded, and a program that cannot be removed is logged", async () => {
    const data = new MemoryFolder(["Program/old/App.exe", _path]);
    data.KeepsFolders = true;
    const errors = CollectErrors();
    Assert.deepEqual(await NewFile(data).Provide(), ["/data/Program/old/App.exe"]);
    await NewFile(data, errors.Log).Remove();
    Assert.deepEqual(errors.Texts, ["Error: kept Program/new"]);
});