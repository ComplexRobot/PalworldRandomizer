/** A file of a test folder that a check must pass, or fail with the messages expected. */
export interface ILintCase {
    /** The path of the file in the test folder, with forward slashes. */
    readonly Path: string;

    /** The text of the file. */
    readonly Text: string;

    /** Each message that the check must give the file, as its rule or issue type and line, such as curly:3. */
    readonly Expected: readonly string[];
}