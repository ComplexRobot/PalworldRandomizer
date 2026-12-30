/** What a drag from the window of another program holds: a file by its path, or a text. */
type DraggedValue = Readonly<{
    /** The path of the file. */
    File: string;
}> | Readonly<{
    /** The text. */
    Text: string;
}>;

/** The window of another program, from which the driver drags. */
export interface IDragSource {
    /** Shows the window in its corner of the screen, and gives the point where a press starts the drag. */
    Show(value: DraggedValue): Promise<readonly [number, number]>;

    /**
     * Waits after the first moves until the pointer may leave the window. Mutter breaks a drag off when the pointer has
     * left the window before Mutter took the drag over.
     */
    WaitForDrag(): Promise<void>;

    /** Waits for the end of the drag and hides the window. */
    End(): Promise<void>;
}