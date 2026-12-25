import { BaseDirectory, mkdir, readTextFile, remove, rename, writeTextFile } from "@tauri-apps/plugin-fs";
import { AppDataPlace } from "./AppDataPlace.ts";
import type { IDraftedFile } from "./IDraftedFile.js";
import { IsSystemError } from "./IsSystemError.ts";

/** The errors of the system for a missing file or folder. */
const _missing: readonly number[] = [2, 3];

/** The errors of the system for a file that exists already, on Linux and macOS and on Windows. */
const _exists: readonly number[] = [17, 80];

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
            return await readTextFile(this._path, AppDataPlace);
        } catch (error: unknown) {
            if (IsSystemError(error, _missing)) {
                return null;
            }

            throw error;
        }
    }

    /** Creates the draft, and its folder when that is missing. */
    public async TryDraft(): Promise<boolean> {
        await mkdir(this._folder, { ...AppDataPlace, recursive: true });

        try {
            await writeTextFile(this._draft, "", { ...AppDataPlace, createNew: true });
            return true;
        } catch (error: unknown) {
            if (IsSystemError(error, _exists)) {
                return false;
            }

            throw error;
        }
    }

    /** Writes the text in the place of what the draft held. */
    public async WriteDraft(text: string): Promise<void> {
        await writeTextFile(this._draft, text, AppDataPlace);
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
            await remove(this._draft, AppDataPlace);
        } catch (error: unknown) {
            if (!IsSystemError(error, _missing)) {
                throw error;
            }
        }
    }
}