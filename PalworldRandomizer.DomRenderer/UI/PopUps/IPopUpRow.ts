import type { ReactNode } from "react";

/** A row of a pop-up list. */
export interface IPopUpRow {
    /** The key that tells the row from the others of its list. */
    readonly Key: string | number;

    /** What the row shows. */
    readonly Content: ReactNode;

    /** Whether the row is the current choice, which has the check mark. Left out in a list that marks no choice. */
    readonly IsCurrent?: boolean;

    /** Acts on a pick of the row, once the list is closed. */
    readonly OnPick: () => void;
}