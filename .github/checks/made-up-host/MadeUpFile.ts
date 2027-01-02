import type { IGameFile } from "../../../PalworldRandomizer.DomRenderer/UI/Host/IGameFile.js";
import type { MadeUpItem } from "./MadeUpItem.ts";

/** A file or a folder that the made-up host gave to the UI. */
export class MadeUpFile implements IGameFile {
    /** The path, or the name alone in a browser. */
    public readonly Text: string;

    /** The path on the made-up disk. */
    public readonly Path: string;

    /** Whether a browser can remember the file for the next visit. The desktop app remembers every path. */
    public readonly CanBeKept: boolean;

    /** What lay at the path when a browser first read the file, or null before that. */
    private _firstLook: MadeUpItem | null = null;

    /** Keeps what the UI shows, where the file lies and whether a browser can remember it. */
    public constructor(text: string, path: string, canBeKept: boolean) {
        this.Text = text;
        this.Path = path;
        this.CanBeKept = canBeKept;
    }

    /** Notes what lies at the path when a browser reads the file, if it did not read it before. */
    public Look(item: MadeUpItem | null): void {
        this._firstLook ??= item;
    }

    /** Whether something else than at the first look lies at the path now. */
    public HasChanged(item: MadeUpItem | null): boolean {
        return this._firstLook !== null && this._firstLook !== item;
    }
}

/** The file as this host made it. Throws for one that a test or another host made, as the real hosts do. */
export function OwnFile(file: IGameFile): MadeUpFile {
    if (!(file instanceof MadeUpFile)) {
        throw new TypeError(`The made-up host did not make the file ${file.Text}.`);
    }

    return file;
}