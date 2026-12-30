/** What became of one check. */
export interface ICheckResult {
    /** The name of the check, which says what the user would miss. */
    readonly Name: string;

    /**
     * Each try of the check in their order: null for a try that passed, and else the step that failed with what the app
     * showed.
     */
    readonly Tries: readonly (string | null)[];
}