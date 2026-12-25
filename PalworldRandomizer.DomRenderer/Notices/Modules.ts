import { readdir } from "node:fs/promises";
import { join } from "node:path";
import type { ILibrary } from "./ILibrary.ts";
import type { JsonValue } from "./JsonValue.ts";
import { ReadLicenseFiles, ReadText } from "./LicenseFiles.ts";
import { OwnLicense } from "./OwnLicense.ts";
import { ReadJson } from "./ReadJson.ts";

/** The folder of the package from which a file comes. */
const _packageFolder = /^.*node_modules\/(?:@[^/]+\/)?[^/]+/;

/** The file in which a package without a license text describes itself in the format of SPDX. */
const _spdxFile = "LICENSE.spdx";

/** The line of such a file that says who holds the copyright. */
const _spdxCopyright = /^PackageCopyrightText: (.+)$/m;

/** The name of the author in the file package.json, which gives it as a text or as an object with details. */
function AuthorName(author: JsonValue): string {
    return author.IsText() ? author.Text() : author.Field("name").Text();
}

/** The copyright that the SPDX file of the package in the folder names, or an empty text without such a file. */
async function SpdxCopyright(folder: string): Promise<string> {
    const names = await readdir(folder);
    const text = names.includes(_spdxFile) ? await ReadText(join(folder, _spdxFile)) : "";
    const holder = _spdxCopyright.exec(text)?.[1];
    return holder === undefined ? "" : `Copyright ${holder}`;
}

/** The package in the folder. */
async function ReadModule(folder: string): Promise<ILibrary> {
    const description = await ReadJson(join(folder, "package.json"));
    const name = description.Field("name").Text();
    const version = description.Field("version").Text();
    const author = description.OptionalField("author");
    return {
        Title: `${name} ${version}`,
        License: description.OptionalField("license")?.Text() ?? OwnLicense,
        Copyright: author === null ? await SpdxCopyright(folder) : `Copyright ${AuthorName(author)}`,
        Source: `https://www.npmjs.com/package/${name}/v/${version}`,
        Files: await ReadLicenseFiles(folder),
    };
}

/** The npm packages with code in the scripts that the bundler made, as its lists of them say. */
export async function ReadModules(lists: readonly string[]): Promise<readonly ILibrary[]> {
    const bundles = await Promise.all(lists.map(ReadJson));
    const folders = bundles.flatMap(bundle => [...bundle.Field("outputs").Fields().values()])
        .flatMap(script => [...script.Field("inputs").Fields()])
        .filter(([, part]) => part.Field("bytesInOutput").Count() > 0)
        .flatMap(([path]) => _packageFolder.exec(path) ?? []);
    return Promise.all(Array.from(new Set(folders), ReadModule));
}