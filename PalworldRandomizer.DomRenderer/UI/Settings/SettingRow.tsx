import { type ReactNode, useId } from "react";
import type { LabeledControl } from "./LabeledControl.ts";
import { RowTexts } from "./RowTexts.tsx";

/** What the row of a setting shows. */
interface ISettingRowProperties {
    /** Draws the control of the setting, which takes the attributes. */
    readonly children: (attributes: LabeledControl) => ReactNode;

    /** The label of the control. */
    readonly Label: string;

    /** What the setting does. */
    readonly Description: string;

    /** Whether the setting has no effect now, so that the row is gray and its control is disabled. */
    readonly IsDisabled?: boolean;
}

/** The row of a setting with one control: its label, its description and the control. */
export function SettingRow(properties: ISettingRowProperties): ReactNode {
    const { Label: label, IsDisabled: isDisabled = false } = properties;
    const controlId = useId();
    const descriptionId = useId();
    return <div className="setting-row" data-disabled={isDisabled}>
        <RowTexts Label={label} ControlId={controlId} Description={properties.Description}
            DescriptionId={descriptionId} />
        <div className="setting-control">
            {properties.children({
                id: controlId, "aria-label": label, "aria-describedby": descriptionId, disabled: isDisabled,
            })}
        </div>
    </div>;
}