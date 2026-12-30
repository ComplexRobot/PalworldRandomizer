/** An error came that nothing caught, or something logged one after its test file. */
export interface ILateError {
    /** What the message tells. */
    readonly Kind: "LateError";

    /** The path of the test file that started the work with the error, from the folder of the renderer. */
    readonly File: string;

    /** The error as a short text. */
    readonly Error: string;

    /** The error with its place in the code. */
    readonly Failure: string;
}