/** What a run of C# tests told. */
export interface ICSharpRun {
    /** Why each test failed, by its class and its name, or null when it passed. */
    readonly Failures: ReadonlyMap<string, string | null>;

    /** What kept the run from its end, such as a crash, or null when it came there. */
    readonly Abort: string | null;
}