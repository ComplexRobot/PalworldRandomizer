/** A word that marks a character on its tile. */
export interface IMarkWord {
    /** The word. */
    readonly Text: string;

    /** The code of the language in which the game has the word, or null for a text of the UI. */
    readonly Language: string | null;
}