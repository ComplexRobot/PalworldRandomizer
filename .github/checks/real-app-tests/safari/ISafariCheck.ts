import type { SafariStage } from "./SafariStage.ts";

/** A check in the real Safari, which stands alone. */
export interface ISafariCheck {
    /** What the user would miss. */
    readonly Name: string;

    /** What the page logs as an error because of what the check does. Every other error of a page fails the part. */
    readonly ExpectedErrors?: readonly RegExp[];

    /** Runs the check, and fails with the step that did and what the page showed. */
    Run(stage: SafariStage): Promise<void>;
}