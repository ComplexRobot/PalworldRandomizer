import type { Stage } from "./Stage.ts";

/**
 * What a check needs: the window manager of the system, input alone, or neither. A check without input runs apart from
 * the others and beside them, or alone when other apps on the machine would change the time that it measures, or
 * when its message covers theirs.
 */
type CheckKind = "Window" | "Input" | "Apart" | "Alone";

/** A check of the real app, which stands alone. */
export interface ICheck {
    /** What the user would miss. */
    readonly Name: string;

    /** What the check needs. */
    readonly Kind: CheckKind;

    /**
     * Whether macOS or its web view can fail the check alone, so that it runs on a Mac too. The checks in MacChecks.ts
     * run only there and leave this out.
     */
    readonly IsForMac?: true;

    /**
     * What the app writes into its error log because of the check. Each entry has to hold one of these texts. Any other
     * entry makes a failed try, also when it comes late.
     */
    readonly LoggedErrors?: readonly string[];

    /** Runs the check, and fails with the step that did and what the app showed. */
    Run(stage: Stage): Promise<void>;
}