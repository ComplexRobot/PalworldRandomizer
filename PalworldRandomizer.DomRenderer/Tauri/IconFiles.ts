import { readFile } from "@tauri-apps/plugin-fs";
import { PngType } from "../Renderer/PngType.ts";
import type { IIconFiles } from "../UI/Host/IIconFiles.js";
import { AppDataPlace } from "./AppDataPlace.ts";
import { IsSystemError } from "./IsSystemError.ts";

/** The folder in the app's data folder in which .NET saves the icons. */
const _folder = "Images";

/** The errors of the system for a file that is missing, and that of Windows for a missing folder. */
const _missing: readonly number[] = [2, 3];

/** The icon files that .NET saved. The capability Icons lets the page read them and do nothing else with them. */
export class IconFiles implements IIconFiles {
    /** The picture in the file of the icon, or null when the file is missing. Rejects with the error of the system. */
    public async Read(name: string): Promise<Blob | null> {
        try {
            return new Blob([await readFile(`${_folder}/${name}`, AppDataPlace)], { type: PngType });
        } catch (error: unknown) {
            if (IsSystemError(error, _missing)) {
                return null;
            }

            throw error;
        }
    }
}