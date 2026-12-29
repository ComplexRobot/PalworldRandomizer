import { createStore, type StoreApi } from "zustand/vanilla";
import type { ISettingsLayout } from "./ISettingsLayout.ts";

/** The layout of the Settings page in a tab, as components follow and change it. */
export type SettingsLayout = StoreApi<ISettingsLayout>;

/** The layout of a new tab, which stays as long as the tab. */
export function NewSettingsLayout(): SettingsLayout {
    return createStore((): ISettingsLayout => ({ AreLicensesOpen: false, LicensesTop: 0, ShowsAllFiles: false }));
}