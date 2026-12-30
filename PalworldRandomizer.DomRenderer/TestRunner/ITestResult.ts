/** What became of one test. */
export interface ITestResult {
    /** The name of the test. */
    readonly Name: string;

    /** Why the test failed, or null when it passed. */
    readonly Failure: string | null;
}