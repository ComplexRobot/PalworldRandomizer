import type { TerminatedPayload } from "@tauri-apps/plugin-shell";
import type { PageFrameKind } from "./AppFrame.ts";

/** The side of the window that holds its buttons. */
export type WindowButtonSide = "Left" | "Right";

/** The frameless window of the desktop host, whose buttons and move area the page draws. */
export interface IHostWindow {
    /** The side of the window that holds its buttons. */
    readonly ButtonSide: WindowButtonSide;

    /** Shows the window, which the host opens hidden. */
    Show(): void;

    /** Minimizes the window. */
    Minimize(): void;

    /** Maximizes the window. */
    Maximize(): void;

    /** Brings the maximized window back to its place and size. */
    Restore(): void;

    /** Closes the window, which ends the app. */
    Close(): void;

    /** Gives the window a shadow. */
    AddShadow(): void;

    /** Moves the window with the pointer from the press of the left button until its release. */
    StartMove(press: PointerEvent): void;

    /** Tells whether the window is maximized each time its size changed. */
    WatchMaximized(tell: (isMaximized: boolean) => void): void;
}

/** The app's .NET process, with one frame a line on its standard input and output. */
export interface IAppProcess {
    /** Settles with how the process ended. */
    readonly Ended: Promise<TerminatedPayload>;

    /** Settles once the process started, and rejects when it did not start. */
    Started(): Promise<void>;

    /** Hands take the lines that the process wrote so far, and from then on each new one. */
    TakeLines(take: (line: string) => void): void;

    /** Sends the process the frame of the kind with the text, after the frames before it. */
    Send(kind: PageFrameKind, text: string): void;
}