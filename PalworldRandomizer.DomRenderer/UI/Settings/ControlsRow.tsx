import type { ReactNode } from "react";
import type { IRowLook } from "./IRowLook.ts";
import type { IRowPart } from "./IRowPart.ts";
import { LabeledRow } from "./LabeledRow.tsx";
import { RowParts } from "./RowParts.tsx";

/** What a row with several controls shows. */
interface IControlsRowProperties extends Required<IRowLook> {
    /** The controls in their order. */
    readonly Parts: readonly IRowPart[];
}

/** A row whose settings belong together, such as the two ends of a range or the parts of a time. */
export function ControlsRow(properties: IControlsRowProperties): ReactNode {
    const { Parts: parts, ...look } = properties;
    return <LabeledRow {...look} ControlId={null}>
        {attributes => <RowParts Row={attributes} Parts={parts} />}
    </LabeledRow>;
}