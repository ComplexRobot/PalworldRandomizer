import { readdir, readFile } from "node:fs/promises";
import { join } from "node:path";
import type { ILicenseFile } from "./ILicenseFile.ts";

/** The name of a license file whose own name says nothing about it. */
export const LicenseFileName = "LICENSE";

/** The names of files with a license or a notice. */
const _licenseName = /licen[sc]e|^(?:copying|copyright|notice)|third.?party/i;

/** The endings of files that hold code or data beside such a name. */
const _otherEnding = /\.(?:html?|js|json|rs|sh|spdx|toml|ya?ml)$/i;

/** The text of the file without a byte order mark, with the line ends of Unix and no space at the end of a line. */
export async function ReadText(path: string): Promise<string> {
    const text = await readFile(path, "utf8");
    return text.replace(/^\uFEFF/, "").replace(/[ \t\r]+$/gm, "").trim();
}

/** The files with a license or a notice that lie in the folder itself, sorted by name. */
export async function ReadLicenseFiles(folder: string): Promise<readonly ILicenseFile[]> {
    const entries = await readdir(folder, { withFileTypes: true });
    const names = entries.filter(entry => entry.isFile()).map(entry => entry.name)
        .filter(name => _licenseName.test(name) && !_otherEnding.test(name)).sort();
    return Promise.all(names.map(async name => ({ Name: name, Text: await ReadText(join(folder, name)) })));
}