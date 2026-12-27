import type { GameFileName } from "../UI/Host/GameFileName.js";
import { IsFileHandle } from "./IsFileHandle.ts";
import { PageDatabase } from "./PageDatabase.ts";

/** The name and the version of the database of the page. */
const _databaseName = "Palworld-Randomizer";
const _databaseVersion = 1;

/** The part of the database that holds the handle of each kept file by the name of the game file. */
const _storeName = "GameFiles";

/** The handles of the game files that the browser remembers, in the database of the page, which alone can hold them. */
export class KeptHandles {
    /** Holds the handles. */
    private readonly _database: PageDatabase;

    /** Keeps the handles in the database of the page. */
    public constructor(page: Pick<Window, "indexedDB">) {
        this._database = new PageDatabase(page, _databaseName, _databaseVersion, _storeName);
    }

    /** The handle that is kept for the name, or null when none is. Fails with the error of the database. */
    public async Read(name: GameFileName): Promise<FileSystemFileHandle | null> {
        const kept = await this._database.Ask<unknown>("readonly", handles => handles.get(name));
        return IsFileHandle(kept) ? kept : null;
    }

    /**
     * Keeps the handle for the name in the place of the one before, or none for null. Fails with the error of the
     * database.
     */
    public async Save(name: GameFileName, handle: FileSystemFileHandle | null): Promise<void> {
        if (handle === null) {
            await this._database.Ask("readwrite", handles => handles.delete(name));
        } else {
            await this._database.Ask("readwrite", handles => handles.put(handle, name));
        }
    }
}