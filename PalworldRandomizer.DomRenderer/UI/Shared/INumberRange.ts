/** The numbers that the user can choose from. */
export interface INumberRange {
    /** The least number. */
    readonly Least: number;

    /** The greatest number. */
    readonly Greatest: number;

    /** Whether a number may have decimals. Without this member the numbers are whole. */
    readonly IsDecimal?: boolean;
}