/** What the page posted to the workers of .NET. */
export interface IWorkerMessages {
    /** The number of threads that started. */
    Threads: number;

    /** The number of load messages of Emscripten that reached a worker. */
    Loads: number;

    /** For each worker, whether each message that the app kept from it is a load message. */
    readonly Kept: boolean[][];
}