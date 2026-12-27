import type { IPlace } from "./IPlace.ts";

/** Where a part of an arrangement stands. */
export interface IPartPlace {
    /** The name of the part. */
    readonly Part: string;

    /** The place of the part, or that of its strip while the part is hidden. */
    readonly Place: IPlace;

    /** How the strip in the place of the hidden part stands, or null while the part is open. */
    readonly Strip: "Upright" | "Low" | null;
}