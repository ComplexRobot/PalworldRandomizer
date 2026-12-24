import type { ILibrary } from "./ILibrary.ts";
import { LicenseFileName, ReadText } from "./LicenseFiles.ts";

/**
 * The fonts, pictures, programs and parts of programs whose license the project names itself. Each line of the list
 * holds the path of the license file, the license, what it covers and who holds the copyright, with a bar between them.
 * What has no license file has an empty path, and a license file names the holder itself.
 */
export async function ReadAssets(list: string): Promise<readonly ILibrary[]> {
    const lines = (await ReadText(list)).split("\n").map(line => line.split("|"));
    return Promise.all(lines.map(async ([file = "", license = "", title = "", copyright = ""]) => ({
        Title: title,
        License: license,
        Copyright: copyright,
        Source: "",
        Files: file === "" ? [] : [{ Name: LicenseFileName, Text: await ReadText(file) }],
    })));
}