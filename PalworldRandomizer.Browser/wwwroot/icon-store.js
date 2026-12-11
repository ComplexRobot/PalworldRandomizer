// Keeps each icon PNG file as one Blob in the object store Images of the IndexedDB database Palworld-Randomizer,
// under the icon's name.
const databaseName = "Palworld-Randomizer";
const databaseVersion = 1;
const storeName = "Images";
const pngType = "image/png";
const nameSeparator = "\n";

// Opens the database and creates the object store when the database is new.
const open = () => new Promise((resolve, reject) => {
    const request = indexedDB.open(databaseName, databaseVersion);
    request.onupgradeneeded = () => request.result.createObjectStore(storeName);
    request.onsuccess = () => resolve(request.result);
    request.onerror = () => reject(request.error);
});

// Runs the request that work makes on the object store in one transaction of the given mode. Resolves with the
// request's result once the transaction is complete and closes the database either way.
const run = async (mode, work) => {
    const database = await open();
    try {
        return await new Promise((resolve, reject) => {
            const transaction = database.transaction(storeName, mode);
            const request = work(transaction.objectStore(storeName));
            transaction.oncomplete = () => resolve(request.result);
            transaction.onerror = () => reject(transaction.error);
            transaction.onabort = () => reject(transaction.error);
        });
    } finally {
        database.close();
    }
};

// Stores a copy of the bytes of the memory view as the PNG Blob under name, replacing any entry of that name.
// Resolves once the transaction is complete and disposes the view either way.
export const put = async (name, view) => {
    try {
        const blob = new Blob([view.slice()], { type: pngType });
        await run("readwrite", (store) => store.put(blob, name));
    } finally {
        view.dispose();
    }
};

// Resolves with the Blob under name as a data URL, or with null when the store holds no entry of that name.
export const get = async (name) => {
    const blob = await run("readonly", (store) => store.get(name));
    if (!blob) return null;
    return await new Promise((resolve, reject) => {
        const reader = new FileReader();
        reader.onload = () => resolve(reader.result);
        reader.onerror = () => reject(reader.error);
        reader.readAsDataURL(blob);
    });
};

// Resolves with the names of all entries, joined by line feeds.
export const names = async () => (await run("readonly", (store) => store.getAllKeys())).join(nameSeparator);
