import type { GameFileObstacle } from "../UI/Host/GameFileObstacle.js";
import type { FileType } from "./FileType.js";

/** The files of the computer, of which the host lets the user choose one and which it tries to open. */
export interface ISystemFiles {
    /**
     * Opens the dialog of the system with the title and gives the path of the chosen file, or null when the user
     * cancels. The dialog starts in the folder of the present file, or in the present path when that is a folder, and
     * where the system chooses when it is null or out of reach. It shows the files of the first type at first, or every
     * file when no type is given.
     */
    Choose(title: string, types: readonly FileType[], present: string | null): Promise<string | null>;

    /**
     * Tells why the app cannot open and read the file with the path, or null when it can. Rejects with the error of the
     * system for a file that is there and that the system does not let the app read.
     */
    FindFault(path: string): Promise<GameFileObstacle | null>;
}