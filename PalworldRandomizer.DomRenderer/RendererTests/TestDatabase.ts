import { NewWindow } from "./NewWindow.ts";

/** How the browser gives up the changes of the page. */
interface IRefusal {
    /** The error of the transaction. Null as in Chromium when it ends the connection. */
    readonly Error: DOMException | null;

    /** Whether the browser gives up only the next change and saves those after it. */
    readonly IsOnce?: true;
}

/** A request that has its result. */
function RequestWith(result: unknown): object {
    return Object.defineProperty({}, "result", { value: result });
}

/** A target with the properties, which gets the events once the page has had the time to listen for them. */
function TargetWith(properties: PropertyDescriptorMap, events: readonly string[]): EventTarget {
    const target = Object.defineProperties(new EventTarget(), properties);
    queueMicrotask(() => {
        events.forEach(type => {
            target.dispatchEvent(new Event(type));
        });
    });
    return target;
}

/** The store of a transaction, which reads and changes the entries. */
function StoreWith(entries: Map<string, unknown>): object {
    return Object.defineProperties({}, {
        count: { value: (name: string) => RequestWith(entries.has(name) ? 1 : 0) },
        get: { value: (name: string) => RequestWith(entries.get(name)) },
        put: { value: (entry: unknown, name: string) => RequestWith(entries.set(name, entry).size) },
        delete: { value: (name: string) => RequestWith(entries.delete(name)) },
    });
}

/** A browser under test that holds one database with one store, and that fails when the test tells it to. */
export class TestDatabase {
    /** The window of the page. */
    public readonly Page: Pick<Window, "indexedDB">;

    /** How often the page had the browser open the database. */
    public Openings = 0;

    /** The error with which the browser does not open the database, or null while it opens it. */
    public OpeningError: DOMException | null = null;

    /** Whether the page gets the error of an opening at once, as in Firefox, or later by an event, as in Chrome. */
    public ThrowsAtOnce = false;

    /** How the browser gives up each change, or null while it saves them. */
    public Refusal: IRefusal | null = null;

    /** The entries of the store by their names. */
    private readonly _entries = new Map<string, unknown>();

    /** The name of the store, or null before the page has made it. */
    private _storeName: string | null = null;

    /** The connection of the page, or null when it has none that the browser has not ended. */
    private _connection: object | null = null;

    /** Makes the window, whose database is this one. */
    public constructor() {
        this.Page = Object.defineProperty(NewWindow(), "indexedDB", { value: { open: () => this.Open() } });
    }

    /** The entries of the store by their names, as a next visit finds them. */
    public get Entries(): ReadonlyMap<string, unknown> {
        return this._entries;
    }

    /** Ends the connection of the page and does not tell the page. */
    public EndConnection(): void {
        this._connection = null;
    }

    /** Answers the request of the page to open the database. */
    private Open(): EventTarget {
        this.Openings++;

        if (this.OpeningError !== null) {
            if (this.ThrowsAtOnce) {
                throw this.OpeningError;
            }

            return TargetWith({ error: { value: this.OpeningError } }, ["error"]);
        }

        const connection: object = Object.defineProperties({}, {
            createObjectStore: {
                value: (name: string) => {
                    this._storeName = name;
                },
            },
            transaction: {
                value: (name: string, mode: IDBTransactionMode) => this.Begin(connection, name, mode),
            },
        });
        this._connection = connection;
        return TargetWith({ result: { value: connection } },
            this._storeName === null ? ["upgradeneeded", "success"] : ["success"]);
    }

    /** Begins a transaction. Fails on a connection that the browser has ended and for a store that is missing. */
    private Begin(connection: object, name: string, mode: IDBTransactionMode): EventTarget {
        if (connection !== this._connection) {
            throw new DOMException("The database connection is closing.", "InvalidStateError");
        }

        if (name !== this._storeName) {
            throw new DOMException("The database has no such store.", "NotFoundError");
        }

        const refusal = mode === "readwrite" ? this.Refusal : null;
        const entries = refusal === null ? this._entries : new Map(this._entries);

        if (refusal?.IsOnce === true) {
            this.Refusal = null;
        }

        return TargetWith({
            error: { value: refusal?.Error ?? null },
            objectStore: { value: () => StoreWith(entries) },
        }, [refusal === null ? "complete" : "abort"]);
    }
}