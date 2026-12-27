import type { IGameFile } from "../UI/Host/IGameFile.js";

/** A game file in the desktop app, which is its path. */
export class GamePath implements IGameFile {
    /** The path. */
    public readonly Text: string;

    /** Takes the path as it is, whether something is there or not. */
    public constructor(path: string) {
        this.Text = path;
    }
}

/** The path of a file that this host made. Throws for any other file. */
export function PathOf(file: IGameFile): string {
    if (!(file instanceof GamePath)) {
        throw new TypeError("The file does not come from the desktop app.");
    }

    return file.Text;
}