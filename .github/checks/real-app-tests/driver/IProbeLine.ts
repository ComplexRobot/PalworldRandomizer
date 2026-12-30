import type { IWindowState } from "./IWindowState.ts";

/** A line of the native part: a new state of the windows, a word of the window of the drags, or an answer. */
export interface IProbeLine {
    /** The state. */
    readonly State?: IWindowState;

    /** The word. */
    readonly Source?: string;

    /** The number of the order that the line answers. */
    readonly Id?: number;

    /** The answer. */
    readonly Value?: string;

    /** Why the order failed. */
    readonly Error?: string;
}