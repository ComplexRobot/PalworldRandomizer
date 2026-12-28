import type { ReactNode } from "react";
import type { LabeledControl } from "./LabeledControl.ts";

/** One of several controls in the row of a setting, such as an end of a range. */
export interface IRowPart {
    /** What the control is in its row, such as "Minimum", which stands before it. No other part of the row has it. */
    readonly Caption: string;

    /** Whether the control is disabled, also while the rest of its row is not. */
    readonly IsDisabled: boolean;

    /** Draws the control, which takes the attributes. */
    readonly Draw: (attributes: LabeledControl) => ReactNode;
}