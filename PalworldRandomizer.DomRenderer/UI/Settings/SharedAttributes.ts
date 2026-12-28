import type { LabeledControl } from "./LabeledControl.ts";

/** What all controls of a row share: the name of the row, the id of its description and whether it is disabled. */
export type SharedAttributes = Omit<LabeledControl, "id">;