import type { IMemoryView } from "./_framework/dotnet.js";

/** The name of the IndexedDB database that holds the icons. */
const _databaseName = "Palworld-Randomizer";

/** The version of the database, whose first version created the object store. */
const _databaseVersion = 1;

/** The name of the object store that holds each icon PNG file as one Blob under the icon's name. */
const _storeName = "Images";

/** The media type of the icon files. */
const _pngType = "image/png";

/** The text between two names in the text that Names gives. */
const _nameSeparator = "\n";

/** Opens the database and creates the object store when the database is new. */
function Open(): Promise<IDBDatabase> {
    return new Promise<IDBDatabase>((resolve, reject) => {
        const request = indexedDB.open(_databaseName, _databaseVersion);
        request.onupgradeneeded = () => {
            request.result.createObjectStore(_storeName);
        };
        request.onsuccess = () => {
            resolve(request.result);
        };
        request.onerror = () => {
            reject(request.error ?? new Error(`IndexedDB did not open ${_databaseName}.`));
        };
    });
}

/** Runs the work's request in one transaction and gives its result once the transaction is complete. */
async function Run<Result>(mode: IDBTransactionMode,
    work: (store: IDBObjectStore) => IDBRequest<Result>): Promise<Result> {
    const database = await Open();

    try {
        return await new Promise<Result>((resolve, reject) => {
            const transaction = database.transaction(_storeName, mode);
            const request = work(transaction.objectStore(_storeName));
            transaction.oncomplete = () => {
                resolve(request.result);
            };
            transaction.onerror = () => {
                reject(transaction.error ?? new Error(`A transaction on ${_storeName} failed.`));
            };
            transaction.onabort = () => {
                reject(transaction.error ?? new Error(`A transaction on ${_storeName} was aborted.`));
            };
        });
    } finally {
        database.close();
    }
}

/** Reads the Blob as a data URL. */
function ReadDataUrl(blob: Blob): Promise<string> {
    return new Promise<string>((resolve, reject) => {
        const reader = new FileReader();
        reader.onload = () => {
            if (typeof reader.result === "string") {
                resolve(reader.result);
                return;
            }

            reject(new Error("FileReader read no data URL."));
        };
        reader.onerror = () => {
            reject(reader.error ?? new Error("FileReader could not read the icon."));
        };
        reader.readAsDataURL(blob);
    });
}

/** Stores a copy of the view's bytes as the PNG under the name, in place of any entry, and disposes the view. */
export async function Put(name: string, view: IMemoryView): Promise<void> {
    try {
        const png = new Blob([view.slice()], { type: _pngType });
        await Run("readwrite", store => store.put(png, name));
    } finally {
        view.dispose();
    }
}

/** The Blob under the name as a data URL, or null when the store holds no entry of that name. */
export async function Get(name: string): Promise<string | null> {
    const stored = await Run<unknown>("readonly", store => store.get(name));

    if (stored === undefined) {
        return null;
    }

    if (!(stored instanceof Blob)) {
        throw new Error(`The icon store holds no Blob under ${name}.`);
    }

    return ReadDataUrl(stored);
}

/** The names of all entries, joined by line feeds. */
export async function Names(): Promise<string> {
    const keys = await Run("readonly", store => store.getAllKeys());
    return keys.filter(key => typeof key === "string").join(_nameSeparator);
}