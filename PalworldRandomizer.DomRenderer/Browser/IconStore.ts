import { PngType } from "../Renderer/PngType.ts";
import type { IIconFiles } from "../UI/Host/IIconFiles.js";
import { PageDatabase } from "./PageDatabase.ts";

/** The name and the version of the database of the icons. */
const _databaseName = "Palworld-Randomizer-Icons";
const _databaseVersion = 1;

/** The part of the database that holds each icon by its name. */
const _storeName = "Images";

/**
 * The icons of the game, each a PNG file under its name. The database of the browser holds them, so that the next visit
 * finds them. An icon that the database does not take stays in memory until the page closes, and an older one with its
 * name leaves the database, so that the next visit does not take that for the new one.
 */
export class IconStore implements IIconFiles {
    /** Holds the icons. */
    private readonly _database: PageDatabase;

    /** Logs an error of the database. */
    private readonly _log: (error: unknown) => void;

    /** The icons that the database does not hold. */
    private readonly _unkept = new Map<string, Blob>();

    /** The texts of the errors that the log got since the last loading of the game data began. */
    private readonly _logged = new Set<string>();

    /** Keeps the icons in a database of the page, and keeps the log. */
    public constructor(page: Pick<Window, "indexedDB">, log: (error: unknown) => void) {
        this._database = new PageDatabase(page, _databaseName, _databaseVersion, _storeName);
        this._log = log;
    }

    /** Notes that a loading of the game data begins, for which the log gets each error anew. */
    public NoteLoading(): void {
        this._logged.clear();
    }

    /** Whether the store holds an icon with the name. An icon counts as missing while the database fails. */
    public async Has(name: string): Promise<boolean> {
        if (this._unkept.has(name)) {
            return true;
        }

        try {
            return await this._database.Ask("readonly", icons => icons.count(name)) > 0;
        } catch (error: unknown) {
            this.LogOnce(error);
            return false;
        }
    }

    /**
     * The icon with the name, or null when the store holds none. Rejects with the error of the browser. The icon comes
     * as a copy in memory, which a later change of the database cannot take away.
     */
    public async Read(name: string): Promise<Blob | null> {
        const icon = this._unkept.get(name)
            ?? await this._database.Ask<unknown>("readonly", icons => icons.get(name));
        return icon instanceof Blob ? new Blob([await icon.arrayBuffer()], { type: PngType }) : null;
    }

    /** Stores the bytes of a PNG file as the icon with the name, in the place of the one before. */
    public async Write(name: string, png: Uint8Array<ArrayBuffer>): Promise<void> {
        const icon = new Blob([png], { type: PngType });

        try {
            await this._database.Ask("readwrite", icons => icons.put(icon, name));
            this._unkept.delete(name);
        } catch (error: unknown) {
            this.LogOnce(error);
            this._unkept.set(name, icon);
            await this.Forget(name);
        }
    }

    /** Deletes the icon with the name from the database. The log tells when the icon stays there. */
    private async Forget(name: string): Promise<void> {
        try {
            await this._database.Ask("readwrite", icons => icons.delete(name));
        } catch (error: unknown) {
            this.LogOnce(error);
        }
    }

    /**
     * Logs the error of the browser, unless the log has its text from the same loading already, because one cause can
     * fail the requests for hundreds of icons. Throws an error that does not come from the browser.
     */
    private LogOnce(error: unknown): void {
        if (!(error instanceof DOMException)) {
            throw error;
        }

        const text = String(error);

        if (!this._logged.has(text)) {
            this._logged.add(text);
            this._log(error);
        }
    }
}