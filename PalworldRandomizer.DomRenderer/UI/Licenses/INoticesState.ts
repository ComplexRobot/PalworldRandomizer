/** What the section with the licenses has of them. */
export interface INoticesState {
    /** The licenses and notices, or null while the page does not have them. */
    readonly Text: string | null;

    /** Whether the last try to load them failed. */
    readonly HasFailed: boolean;
}