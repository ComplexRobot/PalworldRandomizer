import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import Path from "node:path";
import { RemoveFolder } from "./RemoveFolder.ts";

/** The mode of a program that its owner can run. */
const _programMode = 0o700;

/** A program in the place of xdg-open, which opens pages on Linux, that only writes down the address. */
export class PageOpener {
    /** The folder of the program and of the address that it got. */
    private readonly _folder: string;

    /** The file with the address. */
    private readonly _opened: string;

    /** Takes the folder, which Install makes. */
    public constructor(folder: string) {
        this._folder = folder;
        this._opened = Path.join(folder, "opened");
    }

    /** The address that the app had the program open, or an empty text before that. */
    public get Opened(): string {
        return existsSync(this._opened) ? readFileSync(this._opened, "utf8") : "";
    }

    /**
     * Writes the program into an empty folder, and gives the variables with which the app finds it. Does nothing and
     * gives none on the other systems, where only the browser of the user opens pages.
     */
    public Install(): Readonly<Record<string, string>> {
        if (process.platform !== "linux") {
            return {};
        }

        RemoveFolder(this._folder);
        mkdirSync(this._folder, { recursive: true });
        writeFileSync(Path.join(this._folder, "xdg-open"), `#!/bin/sh\nprintf %s "$1" > '${this._opened}'\n`,
            { mode: _programMode });
        return { PATH: `${this._folder}${Path.delimiter}${process.env.PATH ?? ""}` };
    }
}