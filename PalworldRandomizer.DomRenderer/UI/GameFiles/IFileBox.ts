import type { IGameFile } from "../Host/IGameFile.js";
import type { FileProblem } from "./FileProblem.ts";

/** What the app knows of a game file and its box on Setup. */
export interface IFileBox {
    /** The file in the box, or null while the box is empty. */
    readonly File: IGameFile | null;

    /** Whether the app is still looking whether it can open the file. */
    readonly IsLooking: boolean;

    /** Why the app cannot open the file, or null when it can or is still looking. */
    readonly Problem: FileProblem | null;

    /** Whether the app could not open the file at its start and has had none that it can open since. */
    readonly IsNeeded: boolean;

    /** Whether the next start finds the file, as far as the app knows. */
    readonly IsKept: boolean;
}