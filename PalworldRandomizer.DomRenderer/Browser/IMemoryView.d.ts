/** A view of .NET memory that .NET hands to a script, valid until it is disposed. */
export declare interface IMemoryView {
    /** Copies the viewed bytes into a new array. */
    slice(): Uint8Array<ArrayBuffer>;

    /** Releases the view. */
    dispose(): void;
}