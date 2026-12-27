import type { Direction } from "./Direction.ts";

/** A part of an arrangement. */
interface IArrangedPart {
    /** Tells a part from a split. */
    readonly Kind: "Part";

    /** The share that the part takes of the row or column that holds it, or 1 when none does. */
    readonly Share: number;

    /** The name of the part, which no other part of the whole arrangement has. */
    readonly Name: string;

    /** Whether the user hid the part, so that a strip stands in its place. The part keeps its share meanwhile. */
    readonly IsHidden: boolean;
}

/** An area that a row or a column of smaller arrangements fills. */
interface IArrangedSplit {
    /** Whether the smaller arrangements stand side by side, from the left, or one below the other, from the top. */
    readonly Kind: Direction;

    /** The share that the split takes of the row or column that holds it, or 1 when none does. */
    readonly Share: number;

    /** The smaller arrangements in their order, whose shares together make 1. */
    readonly Areas: readonly Arrangement[];
}

/**
 * How parts fill an area: one part alone, or a row or column of smaller arrangements. It is plain data that JSON keeps
 * whole, and it holds shares in place of sizes, so that it fits an area of any size.
 */
export type Arrangement = IArrangedPart | IArrangedSplit;