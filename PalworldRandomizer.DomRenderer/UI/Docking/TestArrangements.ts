import type { Arrangement } from "./Arrangement.ts";
import { PartAlone, PutAtEdge } from "./ArrangementRules.ts";

/** An arrangement of a main part with one panel above it and one at the right of both over the full height. */
export function NewNestedArrangement(): Arrangement {
    return PutAtEdge(PutAtEdge(PartAlone("Main"), "Above", "Top", 0.25), "Right", "Right", 0.25);
}