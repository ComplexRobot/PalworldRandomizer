import Assert from "node:assert/strict";
import { mkdir, mkdtemp, rm, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { test } from "node:test";
import { DescribedCrates } from "./Crates.ts";
import type { ILibrary } from "./ILibrary.ts";
import type { ILicenseFile } from "./ILicenseFile.ts";
import { JsonValue } from "./JsonValue.ts";
import { LibraryNotices } from "./LibraryNotices.ts";
import { ReadLicenseFiles } from "./LicenseFiles.ts";
import { ReadModules } from "./Modules.ts";
import { NoticeFile } from "./NoticeFile.ts";
import { ReadPackages } from "./Packages.ts";

/** A field of a JSON object that a test plants. */
type Field = readonly [name: string, value: unknown];

/** The folder of the npm package that the tests plant. */
const _module = "node_modules/planted";

/** A library under the license with files of these names, each of which holds its own name. */
function Library(license: string, ...names: readonly string[]): ILibrary {
    const files: readonly ILicenseFile[] = names.map(name => ({ Name: name, Text: `Text of ${name}` }));
    return {
        Title: "planted 1.0.0", License: license, Copyright: "Copyright Planter", Source: "https://localhost/planted",
        Files: files,
    };
}

/** The texts of the notices of the library. */
async function TextsOf(library: ILibrary): Promise<readonly string[]> {
    return (await LibraryNotices(library)).map(notice => notice.Text);
}

/** The object with the fields. */
function Fields(...fields: readonly Field[]): object {
    return Object.fromEntries(fields);
}

/** The JSON text of the object with the fields. */
function Json(...fields: readonly Field[]): string {
    return JSON.stringify(Fields(...fields));
}

/** What cargo metadata says about one crate with the fields beside its name, version, manifest and repository. */
function PlantedMetadata(...fields: readonly Field[]): string {
    const crate = Fields(["name", "planted"], ["version", "1.0.0"], ["manifest_path", "planted/Cargo.toml"],
        ["repository", null], ...fields);
    return Json(["packages", [crate]]);
}

/** Runs the action on a new folder that holds the files, given by their paths and texts, and deletes the folder. */
async function WithFiles<Result>(files: ReadonlyMap<string, string>,
    action: (folder: string) => Promise<Result>): Promise<Result> {
    const folder = await mkdtemp(join(tmpdir(), "notices-"));

    try {
        for (const [path, text] of files) {
            await mkdir(dirname(join(folder, path)), { recursive: true });
            await writeFile(join(folder, path), text);
        }

        return await action(folder.replaceAll("\\", "/"));
    } finally {
        await rm(folder, { recursive: true, force: true });
    }
}

/**
 * Reads the npm packages of a list of the bundler in which a script holds a file of the planted package. The file
 * package.json of the package holds the first text, its file LICENSE.spdx the last one, and the list says the field
 * about the file in the script.
 */
async function ReadPlanted(description: string, said: Field, spdx = ""): Promise<readonly ILibrary[]> {
    const files = new Map([[`${_module}/package.json`, description], [`${_module}/LICENSE.spdx`, spdx]]);
    return WithFiles(files, async folder => {
        const list = `${folder}/Bundle.json`;
        const inputs = Fields([`${folder}/${_module}/index.js`, Fields(said)]);
        await writeFile(list, Json(["outputs", Fields(["UI.js", Fields(["inputs", inputs])])]));
        return ReadModules([list]);
    });
}

await test("a library that offers a choice with MIT gives its MIT license alone", async () => {
    const choice = Library("MIT OR Apache-2.0", "LICENSE-APACHE", "LICENSE-MIT");
    Assert.deepEqual(await TextsOf(choice), ["Text of LICENSE-MIT"]);
    const both = Library("(MIT OR Apache-2.0) AND Unicode-3.0", "LICENSE-APACHE", "LICENSE-MIT", "LICENSE-UNICODE");
    Assert.equal((await TextsOf(both)).length, 3);
});

await test("a library with only the notices of others gets the text of its license and its holder", async () => {
    const [license, others] = await LibraryNotices(Library("MIT", "THIRD-PARTY-NOTICES.TXT"));
    Assert.equal(license?.Name, "planted 1.0.0 (MIT), Copyright Planter");
    Assert.match(license.Text, /^MIT License\n\nPermission is hereby granted/);
    Assert.deepEqual(others, { Name: "planted 1.0.0 (MIT)", Text: "Text of THIRD-PARTY-NOTICES.TXT" });
});

await test("a license from the SPDX list shows no blank for the year or the holder", async () => {
    for (const license of ["0BSD", "BSD-2-Clause", "BSD-3-Clause-Clear", "Boehm-GC", "MIT", "UPL-1.0"]) {
        const [text = ""] = await TextsOf(Library(license));
        Assert.doesNotMatch(text, /<|\.{3}|^copyright/im);
        Assert.match(text, /permi(?:ssion|tted)/i);
    }
});

await test("a license from the SPDX list keeps a true copyright line with an address", async () => {
    const [text = ""] = await TextsOf(Library("LGPL-3.0"));
    Assert.match(text, /^Copyright \(C\) 2007 Free Software Foundation, Inc\. <http:\/\/fsf\.org\/>$/m);
});

await test("a library without a license file fails when nothing names its holder", async () => {
    await Assert.rejects(LibraryNotices({ ...Library("MIT"), Copyright: "" }),
        { message: "planted 1.0.0 has no license file, and nothing says who holds its copyright." });
});

await test("license files in subfolders count as those of others, but hidden and left out ones do not", async () => {
    const paths = ["LICENSE-MIT", ".license_template", ".tool/LICENSE", "inner/tables/LICENSE-UNICODE",
        "inner/LICENSE.rs", "vendor/COPYING", "vendored/COPYING"];
    const files = await WithFiles(new Map(paths.map(path => [path, `Text of ${path}`] as const)),
        folder => ReadLicenseFiles(folder, "vendor"));
    Assert.deepEqual(files.map(file => file.Name), ["LICENSE-MIT", "inner/tables/LICENSE-UNICODE", "vendored/COPYING"]);
    Assert.deepEqual(await TextsOf({ ...Library("MIT OR Apache-2.0"), Files: files }), files.map(file => file.Text));
});

await test("a library whose license asks for its source code gives the address, or fails without one", async () => {
    const library = Library("MPL-2.0", "LICENSE");
    const [notice] = await LibraryNotices(library);
    Assert.equal(notice?.Name, "planted 1.0.0 (MPL-2.0), source code: https://localhost/planted");
    await Assert.rejects(LibraryNotices({ ...library, Source: "" }), /names no address of its source code/);
});

await test("a library with neither a license file nor a license that SPDX knows fails", async () => {
    await Assert.rejects(LibraryNotices(Library("Planted-1.0")), /planted 1\.0\.0 has no license file/);
});

await test("a text stands once below the names that it covers, also when a copy breaks its lines elsewhere", () => {
    const file = NoticeFile([
        { Name: "second", Text: "One text" }, { Name: "first", Text: "One\ntext" }, { Name: "third", Text: "Another" },
    ]);
    Assert.equal(file, `first\nsecond\n\nOne text\n\n${"-".repeat(80)}\n\nthird\n\nAnother`);
});

await test("a field that Cargo leaves out or changes is named with the command", () => {
    const [crate] = DescribedCrates(PlantedMetadata(["license", null], ["authors", []]));
    Assert.deepEqual([crate?.Name, crate?.License, crate?.Copyright], ["planted", null, ""]);
    Assert.throws(() => DescribedCrates(PlantedMetadata(["authors", []])),
        { message: "The output of cargo metadata: the field packages > 0 > license is not there." });
    Assert.throws(() => DescribedCrates(PlantedMetadata(["license", "MIT"], ["authors", "Planter"])),
        { message: "The output of cargo metadata: the field packages > 0 > authors is not a list." });
});

await test("a crate names its authors as the holders, or else the holder for its repository", () => {
    const repository: Field = ["repository", "https://github.com/madsmtm/objc2"];
    const [unnamed] = DescribedCrates(PlantedMetadata(["license", "MIT"], ["authors", []], repository));
    Assert.equal(unnamed?.Copyright, "Copyright Mads Marquart");
    const [named] = DescribedCrates(PlantedMetadata(["license", "MIT"], ["authors", ["First", "Second"]], repository));
    Assert.equal(named?.Copyright, "Copyright First, Second");
});

await test("an npm package without an author takes the holder from its SPDX file", async () => {
    const description = Json(["name", "planted"], ["version", "1.0.0"], ["license", "MIT"]);
    const spdx = "PackageName: planted\nPackageCopyrightText: 2019-2022, Planters\nPackageSummary: planted";
    const [library] = await ReadPlanted(description, ["bytesInOutput", 1], spdx);
    Assert.equal(library?.Copyright, "Copyright 2019-2022, Planters");
    const [unnamed] = await ReadPlanted(description, ["bytesInOutput", 1]);
    Assert.equal(unnamed?.Copyright, "");
});

await test("a field that npm or esbuild changes is named with the file", async () => {
    const description = Json(["name", "planted"], ["version", "1.0.0"], ["author", Fields(["name", "Planter"])]);
    const [library] = await ReadPlanted(description, ["bytesInOutput", 1]);
    Assert.equal(library?.Title, "planted 1.0.0");
    Assert.equal(library.License, "a license of its own");
    Assert.equal(library.Copyright, "Copyright Planter");
    Assert.deepEqual(await ReadPlanted(description, ["bytesInOutput", 0]), []);
    await Assert.rejects(ReadPlanted(description, ["bytes", 1]),
        /Bundle\.json: the field outputs > UI\.js > inputs > .*planted\/index\.js > bytesInOutput is not there\.$/);
    await Assert.rejects(ReadPlanted(Json(["name", "planted"], ["version", 1]), ["bytesInOutput", 1]),
        /planted[\\/]package\.json: the field version is not a text\.$/);
});

await test("a file that holds no JSON is named", () => {
    Assert.throws(() => JsonValue.Parse("planted.json", "{"), { message: "planted.json holds no JSON." });
});

await test("a NuGet package fails when neither it nor the list of the check names its license", async () => {
    const description = "<package><metadata><id>planted</id><version>1.0.0</version></metadata></package>";
    const files = new Map([["planted.nuspec", description], ["LICENSE", "Planted license"], ["planted.dll", ""]]);
    await WithFiles(files, async folder => {
        const list = join(folder, "packages.txt");
        await writeFile(list, `${folder}/planted.dll`);
        await Assert.rejects(ReadPackages(list), /planted\.nuspec names no license of planted 1\.0\.0/);
    });
});