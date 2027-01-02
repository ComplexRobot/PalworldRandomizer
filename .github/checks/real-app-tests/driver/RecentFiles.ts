import { existsSync, readdirSync, statSync } from "node:fs";
import Path from "node:path";

/** The files in the folder, if it exists, whose names match and that something wrote since this program started. */
export function RecentFiles(folder: string, name: RegExp): readonly string[] {
    return (existsSync(folder) ? readdirSync(folder) : []).filter(file => name.test(file))
        .map(file => Path.join(folder, file)).filter(file => statSync(file).mtimeMs >= performance.timeOrigin);
}