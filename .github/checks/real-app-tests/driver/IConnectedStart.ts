import type { RunningApp } from "./RunningApp.ts";

/** What each start of an app takes whose probe connects itself to the driver. */
export interface IConnectedStart {
    /** The program of the app. */
    readonly Program: string;

    /** The library of the probe. */
    readonly Probe: string;

    /** The file with the script of the probe. */
    readonly Script: string;

    /** The path of a socket that does not exist yet. macOS takes at most 103 characters. */
    readonly Socket: string;

    /** The variables of the app. */
    readonly Environment: Readonly<NodeJS.ProcessEnv>;

    /** Saves the state of an app whose start failed, as IAppStart says. */
    readonly SaveFailed: (app: RunningApp) => Promise<void>;
}