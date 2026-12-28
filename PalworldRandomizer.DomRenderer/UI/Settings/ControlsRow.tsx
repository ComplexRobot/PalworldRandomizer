import { type ReactNode, useId } from "react";
import type { IRowPart } from "./IRowPart.ts";
import { RowParts } from "./RowParts.tsx";
import { RowTexts } from "./RowTexts.tsx";

/** What a row with several controls shows. */
interface IControlsRowProperties {
    /** The name of the row. */
    readonly Label: string;

    /** What the settings of the row do. */
    readonly Description: string;

    /** Whether the settings have no effect now, so that the row is gray and every control is disabled. */
    readonly IsDisabled: boolean;

    /** The controls in their order. */
    readonly Parts: readonly IRowPart[];
}

/** A row whose settings belong together, such as the two ends of a range or the parts of a time. */
export function ControlsRow(properties: IControlsRowProperties): ReactNode {
    const { Label: label, IsDisabled: isDisabled } = properties;
    const descriptionId = useId();
    return <div className="setting-row" data-disabled={isDisabled}>
        <RowTexts Label={label} ControlId={null} Description={properties.Description} DescriptionId={descriptionId} />
        <div className="setting-control">
            <RowParts Row={{ "aria-label": label, "aria-describedby": descriptionId, disabled: isDisabled }}
                Parts={properties.Parts} />
        </div>
    </div>;
}