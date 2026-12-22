import type { TerminatedPayload } from "@tauri-apps/plugin-shell";

/** The app's .NET process. */
export interface IAppProcess {
    /** Settles with how the process ended. */
    readonly Ended: Promise<TerminatedPayload>;

    /** Starts the process unless it started before. Settles once it runs, and rejects when it did not start. */
    Start(): Promise<void>;

    /** Hands the process the text of an error of the page, which it adds to the error log. Starts it when needed. */
    ReportError(text: string): void;
}