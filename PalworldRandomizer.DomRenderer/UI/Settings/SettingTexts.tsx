import type { ReactNode } from "react";

/** What the texts of a setting say, and the control that they belong to. */
interface ISettingTextsProperties {
    /** The id of the control. */
    readonly ControlId: string;

    /** The id of the description, by which the control names it. */
    readonly DescriptionId: string;

    /** The label of the control. */
    readonly Label: string;

    /** What the setting does. */
    readonly Description: string;
}

/** The label and the description of a setting, one below the other. */
export function SettingTexts(properties: ISettingTextsProperties): ReactNode {
    return <>
        <label className="setting-label" htmlFor={properties.ControlId}>{properties.Label}</label>
        <p className="setting-description" id={properties.DescriptionId}>{properties.Description}</p>
    </>;
}