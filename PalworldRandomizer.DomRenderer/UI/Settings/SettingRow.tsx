import { type HTMLAttributes, type ReactNode, useId } from "react";

/** The attributes that give a control the label and the description of its row. */
type LabeledControl = Pick<HTMLAttributes<HTMLElement>, "id" | "aria-describedby">;

/** What the row of a setting shows. */
interface ISettingRowProperties {
    /** Draws the control of the setting, which takes the attributes. */
    readonly children: (attributes: LabeledControl) => ReactNode;

    /** The label of the control. */
    readonly Label: string;

    /** What the setting does. */
    readonly Description: string;
}

/** The row of a setting: its label over its description, and its control beside them, or below in a narrow page. */
export function SettingRow(properties: ISettingRowProperties): ReactNode {
    const controlId = useId();
    const descriptionId = useId();
    return <div className="setting-row">
        <div className="setting-texts">
            <label className="setting-label" htmlFor={controlId}>{properties.Label}</label>
            <p className="setting-description" id={descriptionId}>{properties.Description}</p>
        </div>
        <div className="setting-control">
            {properties.children({ id: controlId, "aria-describedby": descriptionId })}
        </div>
    </div>;
}