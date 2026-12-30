/** How one run of a test ended. */
export interface ITestEnd {
    /** What went wrong, or null when the test passed. */
    readonly Failure: string | null;

    /** Whether an error came that no step expected. A test before on the same page can have caused it too. */
    readonly HasError: boolean;

    /** How often the test started the app. */
    readonly Starts: number;
}