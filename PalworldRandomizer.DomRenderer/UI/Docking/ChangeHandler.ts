import type { ArrangementChange } from "./ArrangementChange.ts";

/**
 * Takes a change that the user makes to an arrangement. A passing change belongs to a drag that goes on, so that the
 * next one can undo it. The drag ends with a change that does not pass, unless it leaves the arrangement as it was.
 */
export type ChangeHandler = (change: ArrangementChange, isPassing?: boolean) => void;