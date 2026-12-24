import {
    BaseDirectory, type ExistsOptions, mkdir, readTextFile, remove, rename, writeTextFile,
} from "@tauri-apps/plugin-fs";
import type { IDraftedFile } from "./IDraftedFile.js";

/** The option of Tauri's functions that has them read a path from the app's data folder. */
const _place: Readonly<ExistsOptions> = { baseDir: BaseDirectory.AppLocalData };

/** The error of the system for a missing file or folder, as Tauri writes it. */
const _missing = /\(os error [23]\)/;

/** The error of the system for a file that exists already, on Linux and macOS and on Windows, as Tauri writes it. */
const _exists = /\(os error (?:17|80)\)/;

/** A file in the app's data folder of the user, through Tauri. Its draft has the same name with .new at the end. */
export class DraftedFile implements IDraftedFile {
    /** The folder of the file, relative to the app's data folder. */
    private readonly _folder: string;

    /** The path of the file, relative to the app's data folder. */
    private readonly _path: string;

    /** The path of the draft, relative to the app's data folder. */
    private readonly _draft: string;

    /** Names the file. The capability of the page has to allow the folder. */
    public constructor(folder: string, name: string) {
        this._folder = folder;
        this._path = `${folder}/${name}`;
        this._draft = `${this._path}.new`;
    }

    /** Reads the file. Throws when the system refuses that. */
    public async Read(): Promise<string | null> {
        try {
            return await readTextFile(this._path, _place);
        } catch (error: unknown) {
            if (_missing.test(String(error))) {
                return null;
            }

            throw error;
        }
    }

    /** Creates the draft, and its folder when that is missing. */
    public async TryDraft(): Promise<boolean> {
        await mkdir(this._folder, { ..._place, recursive: true });

        try {
            await writeTextFile(this._draft, "", { ..._place, createNew: true });
            return true;
        } catch (error: unknown) {
            if (_exists.test(String(error))) {
                return false;
            }

            throw error;
        }
    }

    /** Writes the text in the place of what the draft held. */
    public async WriteDraft(text: string): Promise<void> {
        await writeTextFile(this._draft, text, _place);
    }

    /** Renames the draft. The system does that in one step, so that a reader finds the old text or the new one. */
    public async PutDraft(): Promise<void> {
        await rename(this._draft, this._path, {
            oldPathBaseDir: BaseDirectory.AppLocalData, newPathBaseDir: BaseDirectory.AppLocalData,
        });
    }

    /** Removes the draft. Throws when the system refuses that. */
    public async DropDraft(): Promise<void> {
        try {
            await remove(this._draft, _place);
        } catch (error: unknown) {
            if (!_missing.test(String(error))) {
                throw error;
            }
        }
    }
}