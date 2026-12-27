import type { GameFileName } from "../UI/Host/GameFileName.js";
import type { ISettingsStorage } from "../UI/Host/ISettingsStorage.js";
import { ChangedText, KeptSettings } from "../UI/Settings/SavedSettings.ts";

/** What the settings hold at the names of the game files, which the user may have changed by hand. */
type SavedPaths = Readonly<Partial<Record<GameFileName, unknown>>>;

/** The paths of the game files for the next start, among the settings of the user. */
export class KeptPaths {
    /** The place that keeps the settings. */
    private readonly _storage: ISettingsStorage;

    /** Keeps the paths among the settings in the storage. */
    public constructor(storage: ISettingsStorage) {
        this._storage = storage;
    }

    /**
     * The path that was kept last for the file, or null when none is. Damaged settings hold none, and the UI tells the
     * user about them. Rejects when the system does not let the app read the settings.
     */
    public async Read(name: GameFileName): Promise<string | null> {
        const saved: SavedPaths = KeptSettings(await this._storage.Read());
        const path = saved[name];
        return typeof path === "string" ? path : null;
    }

    /** Keeps the path in the place of the one before, or none for null. */
    public Keep(name: GameFileName, path: string | null): Promise<void> {
        return this._storage.Change(text => ChangedText(text, { [name]: path ?? undefined }));
    }
}