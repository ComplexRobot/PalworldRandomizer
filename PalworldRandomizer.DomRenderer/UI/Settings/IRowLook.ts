import type { IRowTexts } from "./IRowTexts.ts";

/** The texts of a row of the settings and whether it is disabled. */
export interface IRowLook extends IRowTexts {
    /**
     * Whether the settings of the row have no effect now, so that it is gray and every control in it is disabled.
     * Without this member the row is not disabled.
     */
    readonly IsDisabled?: boolean;
}