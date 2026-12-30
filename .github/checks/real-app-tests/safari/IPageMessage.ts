/** What a page in Safari tells the driver: the answer to the script of the number, or a fault that the page showed. */
export interface IPageMessage {
    /** The number of the script. */
    readonly Id?: number;

    /** What the script gave. */
    readonly Value?: string;

    /** Why the script failed. */
    readonly Error?: string;

    /** An error of the page that nothing caught, or a text that the page logged as an error. */
    readonly Fault?: string;
}