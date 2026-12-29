/** The words of the link of a long description. */
export interface IDescriptionLinkWords {
    /** The word while the description is cut, which shows the rest. */
    readonly More: string;

    /** The word while the whole description shows, which cuts it again. */
    readonly Less: string;
}