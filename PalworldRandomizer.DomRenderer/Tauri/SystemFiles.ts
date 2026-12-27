import { invoke } from "@tauri-apps/api/core";
import type { GameFileObstacle } from "../UI/Host/GameFileObstacle.js";
import type { FileType } from "./FileType.js";
import type { ISystemFiles } from "./ISystemFiles.js";

/** The files of the computer, through the commands of the host. The page itself may open none of them. */
export class SystemFiles implements ISystemFiles {
    /** Has the host open the dialog over the window. */
    public Choose(title: string, types: readonly FileType[], present: string | null): Promise<string | null> {
        return invoke("ChooseFile", { title, types, present });
    }

    /** Has the host try the file on a thread that is meant for waiting. */
    public FindFault(path: string): Promise<GameFileObstacle | null> {
        return invoke("FindFileFault", { path });
    }
}