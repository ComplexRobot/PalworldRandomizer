import type { SafariStage } from "./SafariStage.ts";

/** A check in the real Safari, which stands alone. */
export interface ISafariCheck {
    /** What the user would miss. */
    readonly Name: string;

    /** Runs the check, and fails with the step that did and what the page showed. */
    Run(stage: SafariStage): Promise<void>;
}