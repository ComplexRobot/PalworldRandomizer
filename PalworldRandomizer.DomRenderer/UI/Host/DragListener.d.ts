import type { FileDrag } from "./FileDrag.js";

/** Takes each step of a drag with files, and returns whether a box that takes the files is at the place. */
export type DragListener = (drag: FileDrag) => boolean;