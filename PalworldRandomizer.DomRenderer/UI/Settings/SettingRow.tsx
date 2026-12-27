import { type HTMLAttributes, type ReactNode, useId } from "react";
import { SettingTexts } from "./SettingTexts.tsx";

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

/** The row of a setting: its label, its description and its control, one below the other. */
export function SettingRow(properties: ISettingRowProperties): ReactNode {
    const controlId = useId();
    const descriptionId = useId();
    return <div className="setting-row">
        <div className="setting-texts">
            <SettingTexts ControlId={controlId} DescriptionId={descriptionId} Label={properties.Label}
                Description={properties.Description} />
        </div>
        <div className="setting-control">
            {properties.children({ id: controlId, "aria-describedby": descriptionId })}
        </div>
    </div>;
}