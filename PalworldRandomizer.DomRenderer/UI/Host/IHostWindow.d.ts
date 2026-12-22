import type { WindowEdge } from "./WindowEdge.js";

/** The window of a desktop host, whose buttons, move area and edges the UI draws. */
export interface IHostWindow {
    /** The side of the window that holds its buttons. */
    readonly ButtonSide: "Left" | "Right";

    /** Minimizes the window. */
    Minimize(): void;

    /** Maximizes the window, or brings a maximized one back to its place and size. */
    ToggleMaximized(): void;

    /** Closes the window, which ends the app. */
    Close(): void;

    /** Moves the window with the pointer from the press of the left button until its release. */
    StartMove(press: PointerEvent): void;

    /** Moves the edges of the window with the pointer from the press of the left button until its release. */
    StartResize(press: PointerEvent, edges: readonly WindowEdge[]): void;
}