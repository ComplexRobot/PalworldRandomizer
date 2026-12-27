import type { FileDrag } from "./FileDrag.js";
import type { GameFileName } from "./GameFileName.js";
import type { GameFileObstacle } from "./GameFileObstacle.js";
import type { IFileFailure } from "./IFileFailure.js";
import type { IGameFile } from "./IGameFile.js";

/** The choice of the two game files by a host. */
export interface IGameFiles {
    /**
     * Whether the dialog of Choose lets the user switch to all files. Otherwise the UI has a switch of its own, unless
     * the host has no way to show all files, for which this is true too.
     */
    readonly HasAllFilesChoice: boolean;

    /** The file that Keep got last for the name, maybe in an earlier session, or null when none is kept. */
    ReadKept(name: GameFileName): Promise<IGameFile | null>;

    /**
     * Keeps the file for the next session in the place of the one before, or keeps none for null. Settles with whether
     * the next session finds the file.
     */
    Keep(name: GameFileName, file: IGameFile | null): Promise<boolean>;

    /**
     * Why the app cannot open the file at this moment, or null when it can. The UI logs the error in the answer. It
     * also logs one with which this fails, and takes that for the obstacle Unopened. The answer can take any time, and
     * can stay away, as for a drive that does not answer.
     */
    Check(file: IGameFile): Promise<GameFileObstacle | IFileFailure | null>;

    /**
     * Opens the dialog for the file of the name, with files of its type or with all files. Settles with the chosen
     * file, or with null when the user chose none. The UI calls it during a click.
     */
    Choose(name: GameFileName, showsAllFiles: boolean): Promise<IGameFile | null>;

    /**
     * Opens a second dialog for a file in a folder that the first one refuses. The host cannot keep its file. Null
     * where the first dialog refuses no folder.
     */
    readonly ChooseUnkept: ((name: GameFileName) => Promise<IGameFile | null>) | null;

    /** Makes a file from the path that the user typed, without a look at it. Null where the user can type no path. */
    readonly FileAt: ((path: string) => IGameFile) | null;

    /**
     * Has the browser ask for the permission to read the files, and settles once the user answered. The UI calls it
     * during a click. Null where no file needs a permission.
     */
    readonly AskPermission: ((files: readonly IGameFile[]) => Promise<void>) | null;

    /**
     * Hands the callback each step of a drag with files from now on. The callback returns whether a box that takes the
     * files is at the place.
     */
    WatchDrags(changed: (drag: FileDrag) => boolean): void;
}