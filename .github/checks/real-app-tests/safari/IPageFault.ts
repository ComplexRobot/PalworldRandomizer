/** An error that a page told. */
export interface IPageFault {
    /** The number of the page that was open then. */
    readonly Page: number;

    /** The text of the error. */
    readonly Text: string;
}