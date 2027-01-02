import { chmodSync } from "node:fs";
import { OutputOf } from "./OutputOf.ts";

/** The mode of a file that the app can read and save. */
export const FileMode = 0o600;

/** The mode of a folder that the app can use. */
export const FolderMode = 0o700;

/** The group of all users of Windows, by the number that does not depend on the language. */
const _everyone = "*S-1-1-0";

/** Has the system refuse the rights, in the letters of icacls, to everyone on Windows, or set the mode elsewhere. */
export function Refuse(path: string, rights: string, mode: number): void {
    if (process.platform === "win32") {
        OutputOf("icacls", [path, "/deny", `${_everyone}:(${rights})`]);
    } else {
        chmodSync(path, mode);
    }
}

/** Has the system refuse to let anyone read the file. */
export function RefuseReading(path: string): void {
    Refuse(path, "R", 0);
}

/** Takes back what Refuse did. */
export function Allow(path: string, mode: number): void {
    if (process.platform === "win32") {
        OutputOf("icacls", [path, "/remove:d", _everyone]);
    } else {
        chmodSync(path, mode);
    }
}