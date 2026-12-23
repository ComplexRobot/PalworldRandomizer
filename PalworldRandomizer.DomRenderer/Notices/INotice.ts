/** One license text of something that the app ships. */
export interface INotice {
    /** The line that names what the text covers. */
    readonly Name: string;

    /** The license text. */
    readonly Text: string;
}