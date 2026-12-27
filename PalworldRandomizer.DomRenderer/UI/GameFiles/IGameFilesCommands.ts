import type { FileDrag } from "../Host/FileDrag.js";
import type { GameFileName } from "../Host/GameFileName.js";
import type { FollowedState } from "../Shared/FollowedState.ts";
import type { IFileOffers } from "./IFileOffers.ts";
import type { IGameFilesState } from "./IGameFilesState.ts";

/** The game files of the window, as components follow them, and what the user can do with them. */
export interface IGameFilesCommands {
    /** The files and their test, which only the commands change. */
    readonly State: FollowedState<IGameFilesState>;

    /** What the host offers. */
    readonly Offers: IFileOffers;

    /** Opens the dialog for the file and puts the chosen one into its box. Has to run during a click. */
    Choose(name: GameFileName, showsAllFiles: boolean): void;

    /** Does the same with the dialog for files that the host cannot keep. */
    ChooseUnkept(name: GameFileName): void;

    /** Puts the file at the typed path into the box, or empties the box for an empty text. */
    Type(name: GameFileName, text: string): void;

    /**
     * Takes a step of a drag with files over the box of the name, or null beside the boxes. Returns whether a drop
     * there does something.
     */
    TakeDrag(drag: FileDrag, name: GameFileName | null): boolean;

    /** Has the browser ask for the permission to read each file that waits for it. Has to run during a click. */
    AskPermission(): void;

    /** Looks at the files in the boxes again and tests them. */
    Test(): void;

    /** Notes that the user opened a new tab, to which nothing has to point any more. */
    EndNewTabHint(): void;
}