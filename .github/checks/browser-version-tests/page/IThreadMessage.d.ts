/** A message from the page to a worker of .NET, by the fields that tell its kind. */
export declare interface IThreadMessage {
    /** The function that a new thread runs. */
    readonly start_routine?: unknown;

    /** The module of .NET, which a load message of Emscripten holds. */
    readonly wasmModule?: unknown;
}