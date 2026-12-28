import type { ISettingsStorage } from "../Host/ISettingsStorage.js";

/** The key under which the storage of the web page holds what the desktop app keeps in the file of the name. */
export function StorageKey(fileName: string): string {
    return `Palworld-Randomizer/Config/${fileName}`;
}

/** The settings of the name in the local storage of the web page, which every page of the app in the browser shares. */
export function PageStorage(page: Pick<Window, "localStorage">, fileName: string): ISettingsStorage {
    const key = StorageKey(fileName);
    return {
        /** Reads the text. Fails when the browser refuses the storage. */
        Read() {
            return new Promise(resolve => {
                resolve(page.localStorage.getItem(key));
            });
        },

        /** Writes the new text at once. Fails when the browser refuses that, as when it finds no room. */
        Change(change) {
            return new Promise(resolve => {
                page.localStorage.setItem(key, change(page.localStorage.getItem(key)));
                resolve();
            });
        },
    };
}