/** The kind of build that shows the UI. */
export type BuildKind = "Desktop" | "Browser";

/** The side of the window that holds its buttons. */
export type WindowButtonSide = "Left" | "Right";

/** An edge of the window, which a drag can move. */
export type WindowEdge = "Left" | "Top" | "Right" | "Bottom";

/** The window of a desktop host, whose buttons, move area and edges the UI draws. */
export interface IHostWindow {
    /** The side of the window that holds its buttons. */
    readonly ButtonSide: WindowButtonSide;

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

/** What a host supplies to the UI. Holds only standard types. */
export interface IUIHost {
    /** The kind of build that shows the UI. */
    readonly BuildKind: BuildKind;

    /** The window, or null where the browser draws the window itself. */
    readonly Window: IHostWindow | null;

    /** Logs the text of an error that no code of the page handled. */
    ReportError(text: string): void;
}

/** Shows the UI in the document with what the host supplies, and settles once the whole UI shows. */
export type UIStart = (document: Document, host: IUIHost) => Promise<void>;