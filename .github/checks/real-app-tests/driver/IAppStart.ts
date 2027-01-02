import type { RunningApp } from "./RunningApp.ts";
import type { UserData } from "./UserData.ts";

/** What the app gets at a start. */
export interface IAppStart {
    /** The folders of the user. */
    readonly User: UserData;

    /** More variables of its environment. */
    readonly Variables: Readonly<Record<string, string>>;

    /** Whether the start asks for a window that does not show, as a program of Windows that starts the app can. */
    readonly IsHidden: boolean;

    /**
     * Whether the check looks if the app opens in front by itself, so that the driver on macOS does not bring it there.
     * Windows gives the front only to a program that the input of the user started, so the driver there always has to.
     */
    readonly MustOpenInFront: boolean;

    /**
     * Whether the check itself has the machine uncover the window later. The page can show while the driver on Windows
     * looks for what covers it.
     */
    readonly IsUncoveredLater: boolean;

    /** Saves the state of an app whose start failed. The driver calls it before it ends the app. */
    readonly SaveFailed: (app: RunningApp) => Promise<void>;
}