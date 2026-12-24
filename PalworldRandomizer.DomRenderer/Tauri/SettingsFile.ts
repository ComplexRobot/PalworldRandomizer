import type { ISettingsStorage } from "../UI/Host/ISettingsStorage.js";
import type { IDraftedFile } from "./IDraftedFile.js";

/** The milliseconds between two tries to get the draft. */
const _pause = 20;

/**
 * The tries after which the draft counts as left behind by a copy of the app that ended while it saved. A copy that
 * runs has it for a few milliseconds.
 */
const _mostTries = 250;

/** The settings in a file of their own, which every open copy of the app reads and changes. */
export class SettingsFile implements ISettingsStorage {
    /** The file. */
    private readonly _file: IDraftedFile;

    /** Takes each error that stops nothing. */
    private readonly _logError: (error: unknown) => void;

    /** Keeps the settings in the file, and hands logError why the draft of a failed change stays. */
    public constructor(file: IDraftedFile, logError: (error: unknown) => void) {
        this._file = file;
        this._logError = logError;
    }

    /** The text of the file, or null when it is missing. */
    public Read(): Promise<string | null> {
        return this._file.Read();
    }

    /**
     * Saves what the function makes of the text that the file holds once this copy has the draft. The file keeps the
     * old text when that fails.
     */
    public async Change(change: (text: string | null) => string): Promise<void> {
        await this.TakeDraft();

        try {
            await this._file.WriteDraft(change(await this._file.Read()));
            await this._file.PutDraft();
        } catch (error: unknown) {
            await this._file.DropDraft().catch(this._logError);
            throw error;
        }
    }

    /** Waits until this copy of the app has the draft. Removes one that was left behind. */
    private async TakeDraft(): Promise<void> {
        let tries = 0;

        while (!await this._file.TryDraft()) {
            tries += 1;

            if (tries % _mostTries === 0) {
                await this._file.DropDraft();
            }

            await new Promise<void>(resolve => {
                setTimeout(resolve, _pause);
            });
        }
    }
}