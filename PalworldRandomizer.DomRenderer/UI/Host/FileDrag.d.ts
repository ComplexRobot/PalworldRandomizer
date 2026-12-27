import type { IPoint } from "../Shared/IPoint.ts";
import type { IGameFile } from "./IGameFile.js";

/** A step of a drag that carries files from another program over the page. */
export type FileDrag = {
    /** The pointer is over the page. */
    readonly Kind: "Over";

    /** The place of the pointer in the page. */
    readonly Place: IPoint;
} | {
    /** The drag left the page, or the user gave it up. */
    readonly Kind: "Left";
} | {
    /** The user dropped the files, which ends the drag. */
    readonly Kind: "Dropped";

    /** The place of the drop in the page. */
    readonly Place: IPoint;

    /** The dropped files and folders, in their order. */
    readonly Files: readonly IGameFile[];
};