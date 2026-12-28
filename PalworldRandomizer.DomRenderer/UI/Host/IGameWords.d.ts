/**
 * The words of the game for what the lists tell about the characters and the areas, in one language of the app. .NET
 * has put the English word where the game lacks one in that language. A word is null when the game has none in English
 * either.
 */
export interface IGameWords {
    /** The word for every boss, as in Alpha Pal. */
    readonly Alpha: string | null;

    /** The word for a predator, which the game puts before its name, as in Rampaging. */
    readonly Predator: string | null;

    /** The word for a human boss, as in Wanted Fugitive. */
    readonly HumanBoss: string | null;

    /** The word for a tower, which also stands for its boss. */
    readonly TowerBoss: string | null;

    /** The heading of the element types. */
    readonly Element: string | null;

    /** The heading of the kinds of work suitability. */
    readonly WorkSuitability: string | null;

    /** The heading of the level. */
    readonly Level: string | null;

    /** The heading of the number in the Palpedia. */
    readonly PalpediaNumber: string | null;

    /** The word for each element type by its name in the game data, in the order of the game. */
    readonly Elements: ReadonlyMap<string, string | null>;

    /** The word for each kind of work suitability by its name in the game data, in the order of the game. */
    readonly WorkKinds: ReadonlyMap<string, string | null>;
}