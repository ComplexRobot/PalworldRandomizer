import { type ComponentProps, type ReactNode, useId } from "react";
import type { IRowLook } from "./IRowLook.ts";
import { RowTexts } from "./RowTexts.tsx";
import type { SharedAttributes } from "./SharedAttributes.ts";

/** What a row with its controls below or beside its texts shows. */
interface ILabeledRowProperties extends IRowLook, Pick<ComponentProps<typeof RowTexts>, "ControlId" | "NameButton"> {
    /** Draws the controls of the row, which take the attributes. */
    readonly children: (attributes: SharedAttributes) => ReactNode;
}

/** A row of the settings: its name, its description and its controls. */
export function LabeledRow(properties: ILabeledRowProperties): ReactNode {
    const { Label: label, IsDisabled: isDisabled = false } = properties;
    const descriptionId = useId();
    return <div className="setting-row" data-disabled={isDisabled}>
        <RowTexts Label={label} ControlId={properties.ControlId} Description={properties.Description}
            DescriptionId={descriptionId} ButtonWords={properties.ButtonWords} NameButton={properties.NameButton} />
        <div className="setting-control">
            {properties.children({ "aria-label": label, "aria-describedby": descriptionId, disabled: isDisabled })}
        </div>
    </div>;
}