/** What a drag from the window of another program holds: a file by its path, or a text. */
export type DraggedValue = Readonly<{
    /** The path of the file. */
    File: string;
}> | Readonly<{
    /** The text. */
    Text: string;
}>;