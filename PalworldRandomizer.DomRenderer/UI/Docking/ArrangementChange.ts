import type { Arrangement } from "./Arrangement.ts";

/** A change of an arrangement, which returns the new arrangement and leaves the given one as it is. */
export type ArrangementChange = (arrangement: Arrangement) => Arrangement;