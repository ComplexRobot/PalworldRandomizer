import type { InputStep } from "./InputStep.ts";
import type { IPagePlace } from "./IPagePlace.ts";

/** What App needs of a system to drive the app in a window or in a browser, and to see what it shows. */
export interface ISystem {
    /** The key that the shortcuts of the app take. */
    readonly Modifier: string;

    /**
     * Whether the system learns only from the next move what the page answered to a move of a dragged file. A release
     * between the two drops nothing.
     */
    readonly HearsDragsLate: boolean;

    /** Where the page lies, and what else the system told last. */
    readonly State: IPagePlace;

    /** That state as a failure names it. */
    readonly StateText: string;

    /** Runs the body of an async function in the page and gives its answer. */
    Evaluate(script: string): Promise<string>;

    /** Sends the steps as input of the system, one right after the other. */
    Input(steps: readonly InputStep[]): Promise<void>;

    /** Calls the listener after each change of the state until the returned call. */
    Follow(listener: () => void): () => void;

    /**
     * Returns once the app and the window manager handled everything that came before. In a browser it returns once the
     * page answers, which does not tell whether the page got the input before.
     */
    Settle(): Promise<void>;
}