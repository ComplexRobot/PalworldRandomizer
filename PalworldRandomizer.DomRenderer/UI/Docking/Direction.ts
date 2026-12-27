/** The way in which areas follow each other: side by side from the left, or one below the other from the top. */
export type Direction = "Row" | "Column";

/** The names of what an area has in a direction. A point, a size and a place have members of these names too. */
interface IAxis {
    /** The edge at which the area starts, and the distance to it. */
    readonly Start: "Left" | "Top";

    /** The edge at which the area ends. */
    readonly End: "Right" | "Bottom";

    /** The distance between the two edges. */
    readonly Length: "Width" | "Height";
}

/** The names that go with each direction. */
export const Axes: Readonly<Record<Direction, IAxis>> = {
    Row: { Start: "Left", End: "Right", Length: "Width" },
    Column: { Start: "Top", End: "Bottom", Length: "Height" },
};