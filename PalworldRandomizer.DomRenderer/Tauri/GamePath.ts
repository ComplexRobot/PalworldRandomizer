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