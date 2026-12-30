import type { IWindowState } from "../driver/IWindowState.ts";

/** What macOS tells of the windows of the app beside what every system tells. */
export interface IMacWindowState extends IWindowState {
    /** Whether the window is in full screen, once the animation ended. */
    readonly IsFullScreen: boolean;

    /** Whether a click in the middle of the window reaches it. A closed dialog lies over it for a moment more. */
    readonly IsOnTop: boolean;

    /** Whether the box for a path is open over the dialog for a file. */
    readonly HasPathBox: boolean;

    /** The middle of the red button, or null while the window has none. */
    readonly CloseButton: readonly [number, number] | null;

    /** The middle of the green button. */
    readonly ZoomButton: readonly [number, number] | null;
}