/** The name and the version of the database of the icons. */
const _databaseName = "Palworld-Randomizer-Icons";
const _databaseVersion = 1;

/** The part of the database that holds each icon by its name. */
const _storeName = "Images";

/** The media type of the icons. */
const _pngType = "image/png";

/** Opens the database and makes it when it is missing. */
function OpenDatabase(factory: IDBFactory): Promise<IDBDatabase> {
    return new Promise((resolve, reject) => {
        const request = factory.open(_databaseName, _databaseVersion);
        request.addEventListener("upgradeneeded", () => {
            request.result.createObjectStore(_storeName);
        });
        request.addEventListener("success", () => {
            resolve(request.result);
        });
        request.addEventListener("error", () => {
            reject(request.error ?? new Error("The browser did not open the database of the icons."));
        });
    });
}

/** Makes a request in a transaction of its own, and gives its result once the database has saved every change. */
function Complete<Result>(database: IDBDatabase, mode: IDBTransactionMode,
    ask: (icons: IDBObjectStore) => IDBRequest<Result>): Promise<Result> {
    return new Promise((resolve, reject) => {
        const transaction = database.transaction(_storeName, mode);
        const request = ask(transaction.objectStore(_storeName));
        transaction.addEventListener("complete", () => {
            resolve(request.result);
        });
        transaction.addEventListener("abort", () => {
            reject(transaction.error ?? new Error("The database of the icons gave up a request."));
        });
    });
}

/**
 * The icons of the game, each a PNG file under its name. The database of the browser holds them, so that the next visit
 * finds them. An icon that the browser does not let the page keep there stays in memory until the page closes.
 */
export class IconStore {
    /** The window of the page. */
    private readonly _page: Pick<Window, "indexedDB">;

    /** The icons that the database does not hold. */
    private readonly _unkept = new Map<string, Blob>();

    /** The open database, or the failure to open it. Null until the first use. */
    private _database: Promise<IDBDatabase> | null = null;

    /** Keeps the window of the page. */
    public constructor(page: Pick<Window, "indexedDB">) {
        this._page = page;
    }

    /** Whether the store holds an icon with the name. */
    public async Has(name: string): Promise<boolean> {
        return this._unkept.has(name) || (await this.Ask("readonly", icons => icons.count(name)) ?? 0) > 0;
    }

    /** Stores the bytes of a PNG file as the icon with the name, in the place of the one before. */
    public async Write(name: string, png: Uint8Array<ArrayBuffer>): Promise<void> {
        const icon = new Blob([png], { type: _pngType });

        if (await this.Ask("readwrite", icons => icons.put(icon, name)) === null) {
            this._unkept.set(name, icon);
        } else {
            this._unkept.delete(name);
        }
    }

    /** The icon with the name, or null when the store holds none. */
    public async Read(name: string): Promise<Blob | null> {
        const icon = this._unkept.get(name) ?? await this.Ask<unknown>("readonly", icons => icons.get(name));
        return icon instanceof Blob ? icon : null;
    }

    /** What the database answers to the request, or null when the browser does not let the page use the database. */
    private async Ask<Result>(mode: IDBTransactionMode,
        ask: (icons: IDBObjectStore) => IDBRequest<Result>): Promise<Result | null> {
        try {
            this._database ??= OpenDatabase(this._page.indexedDB);
            return await Complete(await this._database, mode, ask);
        } catch (error: unknown) {
            if (error instanceof DOMException) {
                return null;
            }

            throw error;
        }
    }
}