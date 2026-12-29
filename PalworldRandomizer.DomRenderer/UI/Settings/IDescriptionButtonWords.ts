/** The words of the button of a long description, which a screen reader tells before the name of the setting. */
export interface IDescriptionButtonWords {
    /** The words while the description is cut, when the button shows the rest. */
    readonly More: string;

    /** The words while the whole description shows, when the button cuts it again. */
    readonly Less: string;
}