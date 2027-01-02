import { writeFileSync } from "node:fs";
import Path from "node:path";
import { ReadPageScript } from "./ReadPageScript.ts";

/** Writes the script that puts the probe into a page into a file of the folder, and gives the path of the file. */
export function WritePageScript(folder: string): string {
    const file = Path.join(folder, "PageScript.js");
    writeFileSync(file, ReadPageScript());
    return file;
}