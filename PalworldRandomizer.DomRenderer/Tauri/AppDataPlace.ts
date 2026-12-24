import { BaseDirectory, type ExistsOptions } from "@tauri-apps/plugin-fs";

/** The option of Tauri's functions that has them read a path from the app's data folder. */
export const AppDataPlace: Readonly<ExistsOptions> = { baseDir: BaseDirectory.AppLocalData };