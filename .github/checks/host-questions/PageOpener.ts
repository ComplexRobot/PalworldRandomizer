import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import Path from "node:path";
import { WorkFolder } from "./Paths.ts";
import { RemoveFolder } from "./RemoveFolder.ts";

/** The folder of the program and of the address that it got. */
const _folder = Path.join(WorkFolder, "page-opener");

/** The mode of a program that its owner can run. */
const _programMode = 0o700;

/** The file with the address. */
const _opened = Path.join(_folder, "opened");

/**
 * Puts a program in the place of xdg-open, which opens pages on Linux, that only writes down the address. Gives the
 * variables with which the app finds it, or none on the other systems, where only the browser of the user opens pages.
 */
export function PageOpenerVariables(): Readonly<Record<string, string>> {
    if (process.platform !== "linux") {
        return {};
    }

    RemoveFolder(_folder);
    mkdirSync(_folder, { recursive: true });
    writeFileSync(Path.join(_folder, "xdg-open"), `#!/bin/sh\nprintf %s "$1" > '${_opened}'\n`, { mode: _programMode });
    return { PATH: `${_folder}${Path.delimiter}${process.env.PATH ?? ""}` };
}

/** The address that the app had the program open, or an empty text before that. */
export function ReadOpenedPage(): string {
    return existsSync(_opened) ? readFileSync(_opened, "utf8") : "";
}