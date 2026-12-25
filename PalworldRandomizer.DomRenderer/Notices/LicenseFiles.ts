import { readdir, readFile } from "node:fs/promises";
import { join, relative } from "node:path";
import type { ILicenseFile } from "./ILicenseFile.ts";

/** The name of a license file whose own name says nothing about it. */
export const LicenseFileName = "LICENSE";

/** The names of files with a license or a notice. */
const _licenseName = /licen[sc]e|^(?:copying|copyright|notice)|third.?party/i;

/** The endings of files that hold code or data beside such a name. */
const _otherEnding = /\.(?:html?|js|json|rs|sh|spdx|toml|ya?ml)$/i;

/** The path of a file whose name, or that of a folder above it, starts with a period: a setting of a tool. */
const _hidden = /(?:^|\/)\./;

/** The text of the file without a byte order mark, with the line ends of Unix and no space at the end of a line. */
export async function ReadText(path: string): Promise<string> {
    const text = await readFile(path, "utf8");
    return text.replace(/^\uFEFF/, "").replace(/[ \t\r]+$/gm, "").trim();
}

/**
 * The files with a license or a notice in the folder and the folders in it, sorted by their paths. Leaves out the
 * folder inside it that the second argument names, if any, by its path.
 */
export async function ReadLicenseFiles(folder: string, leftOut?: string): Promise<readonly ILicenseFile[]> {
    const entries = await readdir(folder, { recursive: true, withFileTypes: true });
    const paths = entries
        .filter(entry => entry.isFile() && _licenseName.test(entry.name) && !_otherEnding.test(entry.name))
        .map(entry => relative(folder, join(entry.parentPath, entry.name)).replaceAll("\\", "/"))
        .filter(path => !_hidden.test(path) && (leftOut === undefined || !path.startsWith(`${leftOut}/`))).sort();
    return Promise.all(paths.map(async path => ({ Name: path, Text: await ReadText(join(folder, path)) })));
}