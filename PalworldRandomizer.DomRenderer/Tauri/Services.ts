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

/** The view of the page in the window, whose splash the host shows until the page takes its place. */
export interface IPageView {
    /** Puts the page beside the splash, where it draws without covering it. */
    StepAside(): Promise<void>;

    /** Puts the page over the splash and the whole window, whose size it follows from then on. Gives it the keys. */
    Cover(): Promise<void>;
}

/** The message that the user sees when the app cannot go on. */
export interface IMessage {
    /** Shows the heading and the text until the user closes them, which ends the app. */
    Show(heading: string, text: string): void;
}