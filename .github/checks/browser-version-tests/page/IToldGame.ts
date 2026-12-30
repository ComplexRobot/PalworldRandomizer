import type { IGameCharacter } from "../../../../PalworldRandomizer.DomRenderer/UI/Host/IGameCharacter.js";

/** The lists that .NET hands the page with the end of a loading, as far as the tests read them. */
interface IToldLists {
    /** The characters. */
    readonly Characters: readonly Pick<IGameCharacter, "Icon">[];

    /** The areas. */
    readonly Areas: readonly unknown[];
}

/** A game that .NET told the page of. */
export interface IToldGame {
    /** The lists. */
    readonly Lists: IToldLists;

    /** The most milliseconds for which the page stood still at the message, or null while the page still measures. */
    Pause: number | null;
}