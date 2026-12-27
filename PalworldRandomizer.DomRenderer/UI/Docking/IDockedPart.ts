import type { ReactNode } from "react";

/** A part that an arrangement places, and what it shows. */
export interface IDockedPart {
    /** The name of the part in the arrangement. */
    readonly Name: string;

    /** The title of a panel, which the user can hide, or null for a part that always shows and has no header. */
    readonly Title: string | null;

    /** What the part holds. */
    readonly Content: ReactNode;
}