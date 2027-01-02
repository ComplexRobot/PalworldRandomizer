import type { ISystem } from "./ISystem.ts";
import type { IWindowState } from "./IWindowState.ts";

/** What each system offers to drive the desktop app. */
export interface IDesktopSystem extends ISystem {
    /** The state of the windows that the system told last. */
    readonly State: IWindowState;

    /** The last states and inputs, for the text of a failure. */
    readonly History: string;

    /** How many pixels a drag of the window may end beside its goal, because the window manager rounds. */
    readonly MoveError: number;

    /**
     * The milliseconds from a press until a fast drag of the window may begin, or 0 where that needs no pause. A system
     * with a pause takes the drag over at the press, the others after a move.
     */
    readonly DragPause: number;

    /** How far above its middle a check presses a tab, where the title bar of the system lies over that part of it. */
    readonly TitleBarShift: number;

    /** Runs the script as Evaluate does, but among those of the app, where it can do what one of the app can. */
    EvaluateInApp(script: string): Promise<string>;
}