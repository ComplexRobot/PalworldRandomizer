import type { ReactNode } from "react";

/** A row of a pop-up list. */
export interface IPopUpRow {
    /** The key that tells the row from the others of its list. */
    readonly Key: string | number;

    /** What the row shows. */
    readonly Content: ReactNode;

    /** The dimmed text at the right end of the row, if any, such as its shortcut. */
    readonly Hint?: string | undefined;

    /** Whether the row is the current choice, which has the check mark. Left out in a list that marks no choice. */
    readonly IsCurrent?: boolean;

    /** Whether the row can do nothing right now, so that it is dimmed and a pick does nothing. */
    readonly IsDisabled?: boolean;

    /** Whether a line separates the row from the one above it. */
    readonly StartsGroup?: boolean;

    /** Acts on a pick of the row, once the list is closed. */
    readonly OnPick: () => void;
}