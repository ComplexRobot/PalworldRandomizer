import { HasErrorName } from "../Renderer/HasErrorName.ts";

/** The name of the error with which the browsers refuse a transaction on a connection that they have ended. */
const _endedConnection = "InvalidStateError";

/** The error of what failed. Chromium gives none for a transaction that it gives up because it ends the connection. */
function ErrorOf(failed: IDBRequest | IDBTransaction): DOMException {
    return failed.error ?? new DOMException("The browser ended the connection to the database.", "AbortError");
}

/**
 * A database of the page with one store. All requests share one connection. The browser can end it at any time, as
 * Safari does when its process for the network ends, and the next request then opens the database again.
 */
export class PageDatabase {
    /** The window of the page. */
    private readonly _page: Pick<Window, "indexedDB">;

    /** The name of the database. */
    private readonly _name: string;

    /** The version of the database. */
    private readonly _version: number;

    /** The name of the store. */
    private readonly _storeName: string;

    /** The connection, which may still be opening. Null before the first request and after a failed opening. */
    private _connection: Promise<IDBDatabase> | null = null;

    /** Keeps the window of the page and the names. */
    public constructor(page: Pick<Window, "indexedDB">, name: string, version: number, storeName: string) {
        this._page = page;
        this._name = name;
        this._version = version;
        this._storeName = storeName;
    }

    /**
     * Makes the request in a transaction of its own, and gives its result once the database has saved every change.
     * Fails with the error of the database. The browser refuses a transaction once it has ended the connection. Its
     * event close can come later than the next request, or not at all, as a report on WebKit bug 273827 says.
     */
    public async Ask<Result>(mode: IDBTransactionMode,
        ask: (store: IDBObjectStore) => IDBRequest<Result>): Promise<Result> {
        const connection = this.Connect();

        try {
            return await this.Complete(await connection, mode, ask);
        } catch (error: unknown) {
            if (!HasErrorName(error, _endedConnection)) {
                throw error;
            }
        }

        this.Forget(connection);
        return this.Complete(await this.Connect(), mode, ask);
    }

    /** The connection of all requests. Opens the database when the page has none. */
    private Connect(): Promise<IDBDatabase> {
        if (this._connection === null) {
            const connection = this.Open();
            connection.catch(() => {
                this.Forget(connection);
            });
            this._connection = connection;
        }

        return this._connection;
    }

    /** Has the next request open the database, unless another one has opened it since. */
    private Forget(connection: Promise<IDBDatabase>): void {
        if (this._connection === connection) {
            this._connection = null;
        }
    }

    /** Opens the database, and makes it with its store when it is missing. */
    private Open(): Promise<IDBDatabase> {
        return new Promise((resolve, reject) => {
            const request = this._page.indexedDB.open(this._name, this._version);
            request.addEventListener("upgradeneeded", () => {
                request.result.createObjectStore(this._storeName);
            });
            request.addEventListener("success", () => {
                resolve(request.result);
            });
            request.addEventListener("error", () => {
                reject(ErrorOf(request));
            });
        });
    }

    /** Makes the request in a transaction on the connection, and gives its result at the end of the transaction. */
    private Complete<Result>(database: IDBDatabase, mode: IDBTransactionMode,
        ask: (store: IDBObjectStore) => IDBRequest<Result>): Promise<Result> {
        return new Promise((resolve, reject) => {
            const transaction = database.transaction(this._storeName, mode);
            const request = ask(transaction.objectStore(this._storeName));
            transaction.addEventListener("complete", () => {
                resolve(request.result);
            });
            transaction.addEventListener("abort", () => {
                reject(ErrorOf(transaction));
            });
        });
    }
}