import type { DragListener } from "./DragListener.js";

/** The files that the user drags over the page of a host. */
export interface IFileDrags {
    /** Hands the listener each step of a drag with files from now on. */
    Watch(changed: DragListener): void;
}