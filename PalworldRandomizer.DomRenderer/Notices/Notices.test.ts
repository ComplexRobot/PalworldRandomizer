import Assert from "node:assert/strict";
import { test } from "node:test";
import type { ILibrary } from "./ILibrary.ts";
import type { ILicenseFile } from "./ILicenseFile.ts";
import { LibraryNotices } from "./LibraryNotices.ts";
import { NoticeFile } from "./NoticeFile.ts";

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

await test("a library that offers a choice with MIT gives its MIT license alone", async () => {
    const choice = Library("MIT OR Apache-2.0", "LICENSE-APACHE", "LICENSE-MIT");
    Assert.deepEqual(await TextsOf(choice), ["Text of LICENSE-MIT"]);
    const both = Library("(MIT OR Apache-2.0) AND Unicode-3.0", "LICENSE-APACHE", "LICENSE-MIT", "LICENSE-UNICODE");
    Assert.equal((await TextsOf(both)).length, 3);
});

await test("a library with only the notices of others gets the text of its license and its holder", async () => {
    const [license, others] = await LibraryNotices(Library("MIT", "THIRD-PARTY-NOTICES.TXT"));
    Assert.equal(license?.Name, "planted 1.0.0 (MIT), Copyright Planter");
    Assert.match(license.Text, /^MIT License/);
    Assert.deepEqual(others, { Name: "planted 1.0.0 (MIT)", Text: "Text of THIRD-PARTY-NOTICES.TXT" });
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