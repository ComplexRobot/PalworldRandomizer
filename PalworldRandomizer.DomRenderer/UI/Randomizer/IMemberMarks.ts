import type { CharacterKind } from "../Host/CharacterKind.js";

/** What marks an alpha and the kinds of bosses on the tiles. */
export interface IMemberMarks {
    /** The name of the symbol for an alpha, or null when the word has to take its place. */
    readonly AlphaIcon: string | null;

    /** The word for an alpha. */
    readonly Alpha: string;

    /** The word for each kind of bosses. */
    readonly Kinds: Readonly<Record<CharacterKind, string>>;
}