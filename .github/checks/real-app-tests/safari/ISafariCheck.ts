import type { SafariStage } from "./SafariStage.ts";

/** A check in the real Safari, which stands alone. */
export interface ISafariCheck {
    /** What the user would miss. */
    readonly Name: string;

    /** What the app writes into its error log because of the check. Any other entry makes a failed try. */
    readonly LoggedErrors?: readonly string[];

    /** Runs the check, and fails with the step that did and what the page showed. */
    Run(stage: SafariStage): Promise<void>;
}