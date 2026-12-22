import type { StateStorage } from "zustand/middleware";

/**
 * The local storage of the web page. Reports the error of a write that the browser refuses, such as one that finds no
 * room, and goes on without it.
 */
export function PageStorage(page: Pick<Window, "localStorage">, report: (error: unknown) => void): StateStorage {
    return {
        getItem: key => page.localStorage.getItem(key),

        /** Writes the value, or reports the error of the browser. */
        setItem(key, value) {
            try {
                page.localStorage.setItem(key, value);
            } catch (error: unknown) {
                report(error);
            }
        },

        /** Removes the value. */
        removeItem(key) {
            page.localStorage.removeItem(key);
        },
    };
}