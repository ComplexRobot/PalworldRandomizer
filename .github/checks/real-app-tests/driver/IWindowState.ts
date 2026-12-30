import type { IDialog } from "./IDialog.ts";

/** What the system tells of the windows of the app, in the pixels of the screen. */
export interface IWindowState {
    /** The distance of the inside of the window from the left side of the screen. */
    readonly Left: number;

    /** The distance from the top of the screen. */
    readonly Top: number;

    /** The width of the inside of the window. */
    readonly Width: number;

    /** The height. */
    readonly Height: number;

    /** The title of the window. */
    readonly Title: string;

    /** Whether the window shows. */
    readonly IsVisible: boolean;

    /** Whether the window is the one in front, which has the keys. */
    readonly IsActive: boolean;

    /** Whether the window is maximized. */
    readonly IsMaximized: boolean;

    /** Whether the window is minimized. */
    readonly IsMinimized: boolean;

    /** Whether a program holds the mouse, so that a press reaches that program alone. */
    readonly IsMouseHeld: boolean;

    /** Whether the system moves or sizes the window with the pointer, or null where the system does not tell that. */
    readonly IsDragged: boolean | null;

    /** The least width and height of the window, where the system tells other programs of it. */
    readonly LeastSize?: readonly [number, number];

    /** Whether the page fills the window. At the start it lies beside the splash. */
    readonly IsPageInPlace: boolean;

    /** The number of open lists and menus of the system. */
    readonly PopUpCount: number;

    /** The open dialogs and messages. */
    readonly Dialogs: readonly IDialog[];
}