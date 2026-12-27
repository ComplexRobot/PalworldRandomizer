import Assert from "node:assert/strict";
import { test } from "node:test";
import { MemoryStorage, SavedText } from "../UI/Settings/TestSettings.ts";
import { RunOnMac } from "../UI/Shared/TestSystem.ts";
import type { Texts } from "../UI/Texts/Texts.ts";
import { GameFiles } from "./GameFiles.ts";
import { GamePath } from "./GamePath.ts";
import type { ISystemFiles } from "./ISystemFiles.js";
import { KeptPaths } from "./KeptPaths.ts";

/** The path of a file. */
const _path = "/games/Pal-Windows.pak";

/** The path of a mapping file. */
const _mappingsPath = "/games/Mappings.usmap";

/** The texts of the dialogs, each the same as its name. */
const _texts: Texts = Object.fromEntries(["ArchiveDialogTitle", "ArchiveTypeName", "MappingsDialogTitle",
    "MappingsTypeName", "AllFilesTypeName"].map(name => [name, name]));

/** Chooses the path of the test. */
function ChoosePath(): Promise<string | null> {
    return Promise.resolve(_path);
}

/** The files of a computer, on which nothing can be opened and the user chooses the path of the test. */
class PlannedFiles implements ISystemFiles {
    /** What each dialog was opened with. */
    private readonly _dialogs: (readonly unknown[])[] = [];

    /** Answers each dialog. */
    private _answer = ChoosePath;

    /** What each dialog was opened with, in their order. */
    public get Dialogs(): readonly (readonly unknown[])[] {
        return this._dialogs;
    }

    /** Answers each dialog from now on by the function. */
    public AnswerWith(answer: () => Promise<string | null>): void {
        this._answer = answer;
    }

    /** Adds the dialog to the list and gives the answer. */
    public Choose(...dialog: Parameters<ISystemFiles["Choose"]>): Promise<string | null> {
        this._dialogs.push(dialog);
        return this._answer();
    }

    /** Finds nothing at the path of the test, and a folder at every other one. */
    public FindFault(path: string): ReturnType<ISystemFiles["FindFault"]> {
        return Promise.resolve(path === _path ? "Missing" : "Folder");
    }
}

/** Game files on the computer that are kept in the storage. */
function NewGameFiles(files: ISystemFiles, storage = MemoryStorage()): GameFiles {
    return new GameFiles(files, new KeptPaths(storage), () => _texts);
}

await test("the next start finds each kept file beside the other settings until the file is forgotten", async () => {
    const texts = [SavedText("de")];
    const files = NewGameFiles(new PlannedFiles(), MemoryStorage(texts));
    Assert.equal(await files.ReadKept("Archive"), null);
    Assert.equal(await files.Keep("Archive", files.FileAt(_path)), true);
    Assert.equal(await files.Keep("Mappings", files.FileAt(_mappingsPath)), true);
    const next = NewGameFiles(new PlannedFiles(), MemoryStorage(texts));
    Assert.equal((await next.ReadKept("Archive"))?.Text, _path);
    await next.Keep("Archive", null);
    Assert.equal(await next.ReadKept("Archive"), null);
    Assert.deepEqual(JSON.parse(texts.at(-1) ?? ""), { Language: "de", Mappings: _mappingsPath });
});

await test("settings that are damaged or hold no path hold no file", async () => {
    for (const text of ["{", "[]", "{ \"Archive\": 5 }"]) {
        Assert.equal(await NewGameFiles(new PlannedFiles(), MemoryStorage([text])).ReadKept("Archive"), null);
    }
});

await test("a typed path loses the quotation marks around it", () => {
    const files = NewGameFiles(new PlannedFiles());
    Assert.equal(files.FileAt(`"${_path}"`).Text, _path);
    Assert.equal(files.FileAt("/a\"b\"").Text, "/a\"b\"");
});

await test("the look at a file asks for its path, and a file of another host is refused", async () => {
    const files = NewGameFiles(new PlannedFiles());
    Assert.equal(await files.Check(new GamePath(_path)), "Missing");
    Assert.equal(await files.Check(new GamePath("/games")), "Folder");
    Assert.throws(() => files.Check({ Text: _path }), TypeError);
});

await test("the dialog starts at the file of the last start, or at one that the user chose meanwhile", async () => {
    const computer = new PlannedFiles();
    const saved = JSON.stringify({ Archive: "/old/Pal-Windows.pak", Mappings: "/old/Mappings.usmap" });
    const files = NewGameFiles(computer, MemoryStorage([saved]));
    const read = files.ReadKept("Archive");
    await files.Keep("Archive", files.FileAt(_path));
    await Promise.all([read, files.ReadKept("Mappings")]);
    await files.Choose("Archive", false);
    await files.Choose("Mappings", false);
    Assert.deepEqual(computer.Dialogs.map(dialog => dialog.at(-1)), [_path, "/old/Mappings.usmap"]);
});

await test("the dialog for an empty box starts at the other game file, and at nothing without one", async () => {
    const computer = new PlannedFiles();
    const files = NewGameFiles(computer);
    await files.Choose("Mappings", false);
    await files.Keep("Archive", files.FileAt(_path));
    await files.Choose("Mappings", false);
    await files.Keep("Archive", null);
    await files.Keep("Mappings", files.FileAt(_mappingsPath));
    await files.Choose("Archive", false);
    Assert.deepEqual(computer.Dialogs.map(dialog => dialog.at(-1)), [null, _path, _mappingsPath]);
});

await test("the dialog opens also when the system does not let the app read the settings", async () => {
    const refused = { ...MemoryStorage(), Read: () => Promise.reject(new Error("planted")) };
    const files = NewGameFiles(new PlannedFiles(), refused);
    await Assert.rejects(files.ReadKept("Archive"), /planted/);
    Assert.equal((await files.Choose("Archive", false))?.Text, _path);
});

await test("the dialog starts at the kept file and offers its type and all files", async () => {
    const computer = new PlannedFiles();
    const files = NewGameFiles(computer);
    Assert.equal(files.HasAllFilesChoice, true);
    Assert.equal((await files.Choose("Archive", false))?.Text, _path);
    await files.Keep("Mappings", files.FileAt(_mappingsPath));
    computer.AnswerWith(() => Promise.resolve(null));
    Assert.equal(await files.Choose("Mappings", false), null);
    Assert.deepEqual(computer.Dialogs, [
        ["ArchiveDialogTitle", [["ArchiveTypeName", "pak"], ["AllFilesTypeName", "*"]], null],
        ["MappingsDialogTitle", [["MappingsTypeName", "usmap"], ["AllFilesTypeName", "*"]], _mappingsPath],
    ]);
});

await test("on a Mac, the dialog has the type of the file or none", async context => {
    const computer = new PlannedFiles();
    RunOnMac(context);
    const files = NewGameFiles(computer);
    Assert.equal(files.HasAllFilesChoice, false);
    await files.Choose("Archive", false);
    await files.Choose("Archive", true);
    Assert.deepEqual(computer.Dialogs, [["ArchiveDialogTitle", [["ArchiveTypeName", "pak"]], null],
        ["ArchiveDialogTitle", [], null]]);
});

await test("a second dialog opens only after the first has closed, also after one that failed", async () => {
    const computer = new PlannedFiles();
    const files = NewGameFiles(computer);
    computer.AnswerWith(() => Promise.reject(new Error("planted")));
    const first = files.Choose("Archive", false);
    Assert.equal(await files.Choose("Mappings", false), null);
    await Assert.rejects(first, /planted/);
    Assert.equal(computer.Dialogs.length, 1);
    computer.AnswerWith(ChoosePath);
    Assert.equal((await files.Choose("Mappings", false))?.Text, _path);
});