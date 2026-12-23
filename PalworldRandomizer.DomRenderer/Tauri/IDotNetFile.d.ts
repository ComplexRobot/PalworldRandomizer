/** A file of .NET. */
export interface IDotNetFile {
    /** The path of the file in the folder of .NET, with slashes. */
    readonly Path: string;

    /** What the file holds. */
    readonly Data: Uint8Array;
}