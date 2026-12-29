/** An element type or a kind of work suitability of the game. */
export interface IPicturedValue {
    /** Its name in the game data, which is not always the English word. Leaf is Grass, for example. */
    readonly Name: string;

    /** The name under which .NET saved its colored picture, or null when it has none. */
    readonly Icon: string | null;
}