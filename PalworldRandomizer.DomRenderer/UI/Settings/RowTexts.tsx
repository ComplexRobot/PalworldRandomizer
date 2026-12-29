import type { ReactNode } from "react";
import { DescriptionStart } from "./DescriptionStart.ts";
import { DescriptionText } from "./DescriptionText.tsx";
import type { IRowLook } from "./IRowLook.ts";
import { LongDescription } from "./LongDescription.tsx";

/** What the texts of a row show. */
interface IRowTextsProperties extends Omit<IRowLook, "IsDisabled"> {
    /** The id of the control that the name is the label of, or null when the row has a label for each control. */
    readonly ControlId: string | null;

    /** A button with the name that stands in the place of the label, or null for none. */
    readonly NameButton?: ReactNode;

    /** The id of the description, by which each control of the row names it. */
    readonly DescriptionId: string;
}

/** The name of a setting over its description, of which a long one shows only its start at first. */
export function RowTexts(properties: IRowTextsProperties): ReactNode {
    const { ControlId: controlId, Label: label, Description: description, DescriptionId: descriptionId } = properties;
    const start = DescriptionStart(description);
    return <div className="setting-texts">
        {properties.NameButton ?? (controlId === null ? <span className="setting-label">{label}</span>
            : <label className="setting-label" htmlFor={controlId}>{label}</label>)}
        {start === null
            ? <div className="setting-description" id={descriptionId}>
                <DescriptionText Description={description} />
            </div>
            : <LongDescription Label={label} Start={start} Description={description} DescriptionId={descriptionId}
                LinkWords={properties.LinkWords} />}
    </div>;
}