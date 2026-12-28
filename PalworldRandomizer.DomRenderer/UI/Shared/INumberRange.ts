import type { INumberLimits } from "./INumberLimits.ts";

/** The numbers that the user can choose from. */
export interface INumberRange extends INumberLimits {
    /** Whether a number may have decimals. Without this member the numbers are whole. */
    readonly IsDecimal?: boolean;
}