import type { ReactNode } from "react";

/** A part that an arrangement places, and what it shows. */
export interface IDockedPart {
    /** The name of the part in the arrangement. */
    readonly Name: string;

    /** The title of a panel, or null for the main part, which the user cannot hide and which has no header. */
    readonly Title: string | null;

    /** What the part holds. */
    readonly Content: ReactNode;
}