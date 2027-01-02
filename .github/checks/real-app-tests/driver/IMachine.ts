import type { AppStateSaver } from "./AppStateSaver.ts";
import type { IAppStart } from "./IAppStart.ts";
import type { IDragSource } from "./IDragSource.ts";
import type { RunningApp } from "./RunningApp.ts";

/** A system with a screen, on which the checks start the app. */
export interface IMachine {
    /** The window of another program. */
    readonly Source: IDragSource;

    /** What the machine did beside its orders so that the checks could go on, for the summary. */
    readonly Notes: readonly string[];

    /** What saves the state of the apps at the first failed try. */
    readonly StateSaver: AppStateSaver;

    /** What the programs wrote that the driver runs the screens with. Only Linux has such programs. */
    readonly ScreenOutput: string;

    /** Whether an app that StartApart starts leaves the keys and the screen to the one of Start. */
    readonly HidesApps: boolean;

    /** Makes the screen as new after a check that failed, which can leave a drag or a dialog of the system behind. */
    Renew(): Promise<void>;

    /**
     * Takes the pointer to a place beside the app. Windows shows its snap layouts below a pointer that rests on the
     * maximize button, also when another app has opened there in the meantime.
     */
    Rest(): Promise<void>;

    /** Starts an app that gets input, and returns once its probe answers. Uncovers its window unless told otherwise. */
    Start(start: IAppStart): Promise<RunningApp>;

    /** Takes away what covers the window of the app, and gives the window the keys. Only Windows needs this. */
    Uncover(app: RunningApp): Promise<void>;

    /** Starts an app that gets no input, and returns once its probe answers. */
    StartApart(start: IAppStart): Promise<RunningApp>;

    /** Ends the programs of the driver. */
    Close(): void;
}