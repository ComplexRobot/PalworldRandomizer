/** A step of input. A key is named, or is a letter or a sign by itself. */
export type InputStep = Readonly<{
    /** Moves the pointer to the point of the screen. */
    Move: readonly [number, number];
}> | Readonly<{
    /** Presses the button of the mouse: 1 for the left, 2 for the middle and 3 for the right one. */
    Down: 1 | 2 | 3;
}> | Readonly<{
    /** Releases the button. */
    Up: 1 | 2 | 3;
}> | Readonly<{
    /** Presses the key. */
    Press: string;
}> | Readonly<{
    /** Releases the key. */
    Release: string;
}> | Readonly<{
    /** Waits for the milliseconds. */
    Pause: number;
}>;