import type { Stage } from "./Stage.ts";

/**
 * What a check needs: the window manager of the system, input alone, or neither. A check without input runs apart from
 * the others and beside them.
 */
type CheckKind = "Window" | "Input" | "Apart";

/** A check of the real app, which stands alone. */
export interface ICheck {
    /** What the user would miss. */
    readonly Name: string;

    /** What the check needs. */
    readonly Kind: CheckKind;

    /**
     * What the app writes into its error log because of the check. Each entry has to hold one of these texts. Any other
     * entry makes a failed try, also when it comes late.
     */
    readonly LoggedErrors?: readonly string[];

    /** Runs the check, and fails with the step that did and what the app showed. */
    Run(stage: Stage): Promise<void>;
}