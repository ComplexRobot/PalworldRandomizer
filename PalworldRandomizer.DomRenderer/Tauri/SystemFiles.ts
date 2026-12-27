import { invoke } from "@tauri-apps/api/core";
import type { GameFileObstacle } from "../UI/Host/GameFileObstacle.js";
import type { FileType } from "./FileType.js";
import type { ISystemFiles } from "./ISystemFiles.js";

/** The reasons that the host gives. For any other one it rejects with an error for the log. */
const _faults: readonly GameFileObstacle[] = ["Missing", "Folder"];

/** The files of the computer, through the commands of the host. The page itself may open none of them. */
export class SystemFiles implements ISystemFiles {
    /** Has the host open the dialog over the window. Rejects when the host gives anything but a path or null. */
    public async Choose(title: string, types: readonly FileType[], present: string | null): Promise<string | null> {
        const told = await invoke<unknown>("ChooseFile", { title, types, present });

        if (told !== null && typeof told !== "string") {
            throw new TypeError(`The host gave no path of a file: ${JSON.stringify(told)}.`);
        }

        return told;
    }

    /**
     * Has the host try the file on a thread that is meant for waiting. Rejects with the error of the system when that
     * does not let the app read the file, and also when the host gives an unknown reason.
     */
    public async FindFault(path: string): Promise<GameFileObstacle | null> {
        const told = await invoke<unknown>("FindFileFault", { path });
        const fault = _faults.find(known => known === told) ?? null;

        if (fault === null && told !== null) {
            throw new TypeError(`The host gave an unknown reason for a file: ${JSON.stringify(told)}.`);
        }

        return fault;
    }
}