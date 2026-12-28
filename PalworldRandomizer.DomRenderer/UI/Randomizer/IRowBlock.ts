import type { IRandomizerRow } from "./IRandomizerRow.ts";

/** What stands together on the page: the options of a group, each in its row, or one row by itself. */
export interface IRowBlock {
    /** The name of the group of options, or the internal name of the row. */
    readonly Name: string;

    /** Whether the rows are the options of a group. */
    readonly IsGroup: boolean;

    /** The rows in their order. */
    readonly Rows: readonly IRandomizerRow[];
}