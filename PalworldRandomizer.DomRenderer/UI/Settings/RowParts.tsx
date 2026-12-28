import { type ReactNode, useId } from "react";
import type { IRowPart } from "./IRowPart.ts";
import type { LabeledControl } from "./LabeledControl.ts";

/** What the parts of a row share. */
interface IRowProperties {
    /** The name of the row, the id of its description and whether the whole row is disabled. */
    readonly Row: Omit<LabeledControl, "id">;
}

/** What a part of a row shows. */
interface IRowPartProperties extends IRowProperties {
    /** The part. */
    readonly Part: IRowPart;
}

/** What the controls of a row show. */
interface IRowPartsProperties extends IRowProperties {
    /** The control after the parts, if any. */
    readonly children?: ReactNode;

    /** The parts in their order. */
    readonly Parts: readonly IRowPart[];
}

/** A caption and its control, whose name for a screen reader is the name of the row and then the caption. */
function RowPart(properties: IRowPartProperties): ReactNode {
    const { Part: part, Row: row } = properties;
    const isDisabled = row.disabled || part.IsDisabled;
    const controlId = useId();
    return <div className="row-part" data-disabled={isDisabled}>
        <label className="row-part-caption" htmlFor={controlId}>{part.Caption}</label>
        {part.Draw({
            ...row, id: controlId, "aria-label": `${row["aria-label"]}: ${part.Caption}`, disabled: isDisabled,
        })}
    </div>;
}

/** The controls of a row side by side, each part with its caption before it. */
export function RowParts(properties: IRowPartsProperties): ReactNode {
    return <div className="row-parts">
        {properties.Parts.map(part => <RowPart key={part.Caption} Row={properties.Row} Part={part} />)}
        {properties.children}
    </div>;
}