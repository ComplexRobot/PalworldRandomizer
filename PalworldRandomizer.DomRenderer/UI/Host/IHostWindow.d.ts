/** The window of a desktop host, whose title the UI sets and whose buttons and move area it draws. */
export interface IHostWindow {
    /** The side of the window that holds its buttons. */
    readonly ButtonSide: "Left" | "Right";

    /** Whether the UI shows the cursors over the edges that resize the window, because the system does not. */
    readonly NeedsEdgeCursors: boolean;

    /** Gives the window the title, which the system shows for it. */
    SetTitle(title: string): void;

    /** Minimizes the window. */
    Minimize(): void;

    /** Maximizes the window, or brings a maximized one back to its place and size. */
    ToggleMaximized(): void;

    /** Closes the window, which ends the app. */
    Close(): void;

    /**
     * Has the system move the window with the pointer from the press of the left button until its release. The second
     * press of a double click maximizes the window or brings it back instead.
     */
    StartMove(press: MouseEvent): void;
}