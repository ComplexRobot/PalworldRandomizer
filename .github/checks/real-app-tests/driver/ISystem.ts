import type { InputStep } from "./InputStep.ts";
import type { IWindowState } from "./IWindowState.ts";

/** What each system offers to drive an app and to see what it shows. */
export interface ISystem {
    /** The key that the shortcuts of the app take. */
    readonly Modifier: string;

    /** How many pixels a drag of the window may end beside its goal, because the window manager rounds. */
    readonly MoveError: number;

    /** The state of the windows that the system told last. */
    readonly State: IWindowState;

    /** The last states and inputs, for the text of a failure. */
    readonly History: string;

    /** Runs the body of an async function in the page and gives its answer. */
    Evaluate(script: string): Promise<string>;

    /** Does the same among the scripts of the app, where the script can do what one of the app can. */
    EvaluateInApp(script: string): Promise<string>;

    /** Sends the steps as input of the system, one right after the other. */
    Input(steps: readonly InputStep[]): Promise<void>;

    /** Puts the file into the open dialog as its choice, without the button that closes it. */
    Select(path: string): Promise<void>;

    /** Has the open dialog show the files of the type with the name. */
    ChooseType(name: string): Promise<void>;

    /** Clicks the button with the label in the open message, which the page has no part in. */
    ClickMessageButton(label: string): Promise<void>;

    /** Minimizes the window. */
    Minimize(): Promise<void>;

    /** Brings the minimized window back, as a click in a list of windows does. */
    Restore(): Promise<void>;

    /** Calls the listener after each change of the state until the returned call. */
    Follow(listener: () => void): () => void;

    /** Returns once the app and the window manager handled everything that came before. */
    Settle(): Promise<void>;
}