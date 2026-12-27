/** A view of the memory of .NET that .NET hands to a script, valid until it is disposed. */
export declare interface IMemoryView {
    /** The number of the viewed bytes. */
    readonly length: number;

    /** Copies the bytes to the start of the viewed ones. */
    set(source: Uint8Array): void;

    /** Copies the viewed bytes into a new array. */
    slice(): Uint8Array<ArrayBuffer>;

    /** Lets .NET release the viewed bytes. */
    dispose(): void;
}