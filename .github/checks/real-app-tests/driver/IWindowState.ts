import type { IDialog } from "./IDialog.ts";
import type { IPagePlace } from "./IPagePlace.ts";

/** What the system tells of the windows of the app. The page fills the inside of the window. */
export interface IWindowState extends IPagePlace {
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

    /**
     * Whether a press can go to another window than the one below the pointer: a button is down, the window moves with
     * the pointer, or on Linux a program holds the mouse.
     */
    readonly IsMouseHeld: boolean;

    /** Whether the system moves or sizes the window with the pointer, or null where the system does not tell that. */
    readonly IsDragged: boolean | null;

    /** Whether the system counts the window as hung, or null where the system does not tell that. */
    readonly IsHung: boolean | null;

    /** The least width and height of the window, where the system tells other programs of it. */
    readonly LeastSize?: readonly [number, number];

    /** Whether the page fills the window. At the start it lies beside the splash. */
    readonly IsPageInPlace: boolean;

    /** The number of open lists and menus of the system. */
    readonly PopUpCount: number;

    /** The open dialogs and messages. */
    readonly Dialogs: readonly IDialog[];
}