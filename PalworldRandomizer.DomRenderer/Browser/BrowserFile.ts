import type { GameFileObstacle } from "../UI/Host/GameFileObstacle.js";
import type { IFileFailure } from "../UI/Host/IFileFailure.js";
import type { IGameFile } from "../UI/Host/IGameFile.js";
import { AskTwice } from "./AskTwice.ts";
import { IsFileHandle } from "./IsFileHandle.ts";

/** The name of the error of a browser that no longer finds the file. */
const _missingError = "NotFoundError";

/** The state of a permission that the browser gives only after a question to the user. */
const _askedPermission: PermissionState = "prompt";

/** The name of the error with which the browser refuses to ask the user. */
const _refusal = "SecurityError";

/** The number of bytes at the end of a file by which a later look tells whether the file is still the same. */
const _endLength = 1024;

/** A file or a folder that the user chose in the browser. */
export class BrowserFile implements IGameFile {
    /** The name with its ending. */
    public readonly Text: string;

    /** The handle by which the browser remembers the file, or null when it cannot. */
    public readonly Handle: FileSystemFileHandle | null;

    /** The file as it was when the user chose it, or null for a folder and where the handle gives the file. */
    private readonly _file: File | null;

    /** The end of a file without a handle at the first look that could read it, or null before that look. */
    private _end: Uint8Array | null = null;

    /** Keeps the name and what the browser gave for the file: its handle, the file alone, or null for a folder. */
    public constructor(name: string, source: FileSystemFileHandle | File | null) {
        this.Text = name;
        this.Handle = IsFileHandle(source) ? source : null;
        this._file = IsFileHandle(source) ? null : source;
    }

    /**
     * The file with its present contents. A file without a handle keeps its old size once it has changed, and Firefox
     * then reads the new bytes without an error, so call Check first. Fails for a folder and when the browser does not
     * find the file or does not let the page have it.
     */
    public async Open(): Promise<File> {
        const file = this._file ?? await this.Handle?.getFile();

        if (file === undefined) {
            throw new Error(`${this.Text} is a folder.`);
        }

        return file;
    }

    /**
     * Reads the end of the file, because only that proves that the page can read it. Gives null, or why the app cannot
     * use the file, with the error of the browser unless that does not find the file. One without a handle has to end
     * as at the first look, because Firefox also reads a changed one.
     */
    public async Check(): Promise<GameFileObstacle | IFileFailure | null> {
        if (this._file === null && this.Handle === null) {
            return "Folder";
        }

        if (await this.Handle?.queryPermission?.() === _askedPermission) {
            return "NeedsPermission";
        }

        try {
            const file = await this.Open();
            const end = new Uint8Array(await file.slice(-_endLength).arrayBuffer());
            return this.HasChanged(end) ? "Changed" : null;
        } catch (error: unknown) {
            return this.FailureOf(error);
        }
    }

    /** Has the browser ask the user for the permission to read the file. Works only during a click. */
    public async AskPermission(): Promise<void> {
        await AskTwice(async () => this.Handle?.requestPermission?.(), _refusal);
    }

    /** Whether a file without a handle no longer ends as at the first look, whose end this keeps. */
    private HasChanged(end: Uint8Array): boolean {
        if (this.Handle !== null) {
            return false;
        }

        this._end ??= end;
        const { _end: first } = this;
        return end.length !== first.length || end.some((byte, place) => byte !== first[place]);
    }

    /**
     * Why the browser did not let the page read the file, with its error unless it does not find the file. A file
     * without a handle that the page has read before is one that has changed since, for which each browser has an error
     * of its own: Safari says that it does not find the file. Throws an error that does not come from the browser.
     */
    private FailureOf(error: unknown): GameFileObstacle | IFileFailure {
        if (!(error instanceof DOMException)) {
            throw error;
        }

        const hasChanged = this._end !== null;

        if (error.name === _missingError) {
            return hasChanged ? "Changed" : "Missing";
        }

        return {
            Obstacle: hasChanged ? "Changed" : "Unopened",
            Error: new Error(`The app cannot read ${this.Text}: ${String(error)}`, { cause: error }),
        };
    }
}

/** The file as this host made it. Throws for one that another host made. */
export function OwnFile(file: IGameFile): BrowserFile {
    if (!(file instanceof BrowserFile)) {
        throw new Error(`The browser version did not make the file ${file.Text}.`);
    }

    return file;
}