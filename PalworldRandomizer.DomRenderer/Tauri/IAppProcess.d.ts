import type { TerminatedPayload } from "@tauri-apps/plugin-shell";
import type { IDotNetSetup } from "../UI/Host/IDotNetSetup.js";

/** The app's .NET process. */
export interface IAppProcess {
    /** The installation of the .NET that the process needs. */
    readonly DotNet: IDotNetSetup;

    /** Settles with how the process ended. */
    readonly Ended: Promise<TerminatedPayload>;

    /**
     * Starts the process unless it started before. Settles once it runs, which can take until .NET is installed, and
     * rejects when it did not start.
     */
    Start(): Promise<void>;

    /**
     * Settles once the process runs with whether it runs on a .NET that the app installed. Starts it when needed, and
     * rejects when it did not start.
     */
    RunsOnOwnDotNet(): Promise<boolean>;

    /** Hands the process the text of an error of the page, which it adds to the error log. Starts it when needed. */
    ReportError(text: string): void;
}