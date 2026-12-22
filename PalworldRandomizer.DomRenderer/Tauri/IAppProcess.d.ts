import type { TerminatedPayload } from "@tauri-apps/plugin-shell";

/** The app's .NET process. */
export interface IAppProcess {
    /** Settles with how the process ended. */
    readonly Ended: Promise<TerminatedPayload>;

    /** Settles once the process started, and rejects when it did not start. */
    Started(): Promise<void>;

    /** Hands the process the text of an error of the page, which it adds to the error log. */
    ReportError(text: string): void;
}