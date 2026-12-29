/** An element type as the page shows it. */
export interface IListedElement {
    /** Its name in the game data. */
    readonly Name: string;

    /** The word of the game in the language of the app, or its name in the game data where the game has none. */
    readonly Word: string;

    /** The name under which .NET saved its symbol, or null when it has none. */
    readonly Icon: string | null;
}