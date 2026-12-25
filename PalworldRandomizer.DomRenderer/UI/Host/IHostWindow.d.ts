/** The window of a desktop host, whose title the UI sets and whose move area it draws. */
export interface IHostWindow {
    /**
     * Whether the system shows the buttons of the window, over the left end of the tab strip, or the UI draws them at
     * its right end.
     */
    readonly Buttons: "System" | "Drawn";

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
     * Calls changed with whether the window is in full screen, where the system hides its buttons, now and after each
     * change of it. Returns a function that ends the calls.
     */
    WatchFullScreen(changed: (isFullScreen: boolean) => void): () => void;

    /**
     * Calls changed with whether the window is maximized, now and after each change of its size. Returns a function
     * that ends the calls.
     */
    WatchMaximized(changed: (isMaximized: boolean) => void): () => void;

    /**
     * Has the system move the window with the pointer from the press of the left button until its release. The second
     * press of a double click maximizes the window or brings it back instead.
     */
    StartMove(press: MouseEvent): void;
}