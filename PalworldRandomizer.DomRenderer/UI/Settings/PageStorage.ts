import type { ISettingsStorage } from "../Host/ISettingsStorage.js";
import { SettingsName } from "./SettingsName.ts";

/** The key under which the storage of the web page holds the settings. */
export const SettingsKey = `Palworld-Randomizer/Config/${SettingsName}`;

/** The settings in the local storage of the web page, which every page of the app in the browser shares. */
export function PageStorage(page: Pick<Window, "localStorage">): ISettingsStorage {
    return {
        /** Reads the text. Fails when the browser refuses the storage. */
        Read() {
            return new Promise(resolve => {
                resolve(page.localStorage.getItem(SettingsKey));
            });
        },

        /** Writes the new text at once. Fails when the browser refuses that, as when it finds no room. */
        Change(change) {
            return new Promise(resolve => {
                page.localStorage.setItem(SettingsKey, change(page.localStorage.getItem(SettingsKey)));
                resolve();
            });
        },
    };
}