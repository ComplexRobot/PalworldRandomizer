import type { ILibrary } from "./ILibrary.ts";
import { ReadText } from "./LicenseFiles.ts";

/**
 * The fonts, pictures and programs whose license the project names itself. Each line of the list holds the path of the
 * license file, the license and what it covers, with a bar between them.
 */
export async function ReadAssets(list: string): Promise<readonly ILibrary[]> {
    const lines = (await ReadText(list)).split("\n").map(line => line.split("|"));
    return Promise.all(lines.map(async ([file = "", license = "", title = ""]) => ({
        Title: title,
        License: license,
        Copyright: "",
        Source: "",
        Files: [{ Name: "LICENSE", Text: await ReadText(file) }],
    })));
}