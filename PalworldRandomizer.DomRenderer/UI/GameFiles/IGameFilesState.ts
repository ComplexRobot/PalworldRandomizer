import type { GameFileName } from "../Host/GameFileName.js";
import type { IFileBox } from "./IFileBox.ts";
import type { IFileTest } from "./IFileTest.ts";

/** The game files of the window, which every Setup in it shows. */
export interface IGameFilesState {
    /** The box of each file. */
    readonly Boxes: Readonly<Record<GameFileName, IFileBox>>;

    /** The test of the files in the boxes, or null while these files have none. */
    readonly Test: IFileTest | null;

    /** The file whose box is under the files that the user drags, or null for none. */
    readonly DraggedOver: GameFileName | null;

    /** Whether files that the user chose have passed, after which the user goes on in a new tab. */
    readonly IsNewTabNext: boolean;
}