/** An error that came after the end of a test, while no other test ran on its page. */
export interface ILateError {
    /** The name of the test that it belongs to, or null when no test ran on the page. */
    readonly Name: string | null;

    /** The other tests that ran on the page and can have caused it too. None when the error names its test. */
    readonly Others: readonly string[];

    /** What came, as a text for the report. */
    readonly Text: string;
}