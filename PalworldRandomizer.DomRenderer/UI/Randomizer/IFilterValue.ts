/** A value of a filter that the user can choose. */
export interface IFilterValue {
    /** The value, by which the rules know it. */
    readonly Value: string;

    /** What the page calls it in the language of the app, or null when the page needs a text of its own. */
    readonly Word: string | null;

    /** The name under which .NET saved its picture, or null when it has none. */
    readonly Icon: string | null;
}