/** How a process of the tests ended. */
export interface IProcessEnd {
    /** Why the end is a failure, or null when it is none. */
    readonly Failure: string | null;

    /**
     * The errors that nothing caught, and those that something logged after its test file, by the path of the test file
     * that started the work with them.
     */
    readonly LateErrors: ReadonlyMap<string, string>;
}