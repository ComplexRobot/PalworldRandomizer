import type { Arrangement } from "./Arrangement.ts";
import type { IPlace } from "./IPlace.ts";

/** The border between two open neighbors of a row or a column, also when strips stand between them. */
export interface IBorder {
    /** The places of the areas, counted from 0, that lead from the whole arrangement to the row or the column. */
    readonly Path: readonly number[];

    /** Whether the neighbors stand side by side or one below the other. */
    readonly Direction: Exclude<Arrangement["Kind"], "Part">;

    /** The place in the row or the column of the neighbor before the border, counted from 0. */
    readonly Before: number;

    /** The place in the row or the column of the neighbor after the border. */
    readonly After: number;

    /** The names of the open parts of the neighbor before the border. */
    readonly PartsBefore: readonly string[];

    /** The names of those parts of the neighbor before the border that end at the border. */
    readonly PartsAtBorder: readonly string[];

    /** The line at which the neighbor before the border ends, a rectangle without a width or without a height. */
    readonly Place: IPlace;
}