import type { TerminatedPayload } from "@tauri-apps/plugin-shell";

/** The app's .NET process. */
export interface IAppProcess {
    /**
     * Starts the process unless it started before. Settles with how it ended, and rejects when it did not start or
     * found no .NET.
     */
    Run(): Promise<TerminatedPayload>;

    /** Hands the process the text of an error of the page, which it adds to the error log. Starts it when needed. */
    ReportError(text: string): void;
}