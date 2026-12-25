import { BaseDirectory, type ExistsOptions, type RenameOptions } from "@tauri-apps/plugin-fs";

/** The option of Tauri's functions that has them read a path from the app's data folder. */
export const AppDataPlace: Readonly<Required<ExistsOptions>> = { baseDir: BaseDirectory.AppLocalData };

/** The option of Tauri's rename that has it read both paths from there. */
export const AppDataRename: Readonly<RenameOptions> = {
    oldPathBaseDir: AppDataPlace.baseDir, newPathBaseDir: AppDataPlace.baseDir,
};