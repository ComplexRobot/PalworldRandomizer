import { type ReactNode, useId } from "react";
import type { IRowLook } from "./IRowLook.ts";
import type { LabeledControl } from "./LabeledControl.ts";
import { LabeledRow } from "./LabeledRow.tsx";

/** What the row of a setting shows. */
interface ISettingRowProperties extends IRowLook {
    /** Draws the control of the setting, which takes the attributes. */
    readonly children: (attributes: LabeledControl) => ReactNode;
}

/** The row of a setting with one control: its label, its description and the control. */
export function SettingRow(properties: ISettingRowProperties): ReactNode {
    const { children: drawControl, ...look } = properties;
    const controlId = useId();
    return <LabeledRow {...look} ControlId={controlId}>
        {attributes => drawControl({ ...attributes, id: controlId })}
    </LabeledRow>;
}