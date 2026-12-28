import type { ReactNode } from "react";
import { DescriptionBlocks } from "./DescriptionBlocks.ts";

/** What the texts of a row show. */
interface IRowTextsProperties {
    /** The name of the setting. */
    readonly Label: string;

    /** The id of the control that the name is the label of, or null when the row has a label for each control. */
    readonly ControlId: string | null;

    /** A button with the name that stands in the place of the label, or null for none. */
    readonly NameButton?: ReactNode;

    /** What the setting does, whose paragraphs and lists DescriptionBlocks.ts tells apart. */
    readonly Description: string;

    /** The id of the description, by which each control of the row names it. */
    readonly DescriptionId: string;
}

/** The name of a setting over its description. */
export function RowTexts(properties: IRowTextsProperties): ReactNode {
    const { ControlId: controlId, Label: label } = properties;
    return <div className="setting-texts">
        {properties.NameButton ?? (controlId === null ? <span className="setting-label">{label}</span>
            : <label className="setting-label" htmlFor={controlId}>{label}</label>)}
        <div className="setting-description" id={properties.DescriptionId}>
            {DescriptionBlocks(properties.Description).map(({ IsList: isList, Texts: texts }) => isList
                ? <ul key={texts.join()}>{texts.map(text => <li key={text}>{text}</li>)}</ul>
                : <p key={texts.join()}>{texts}</p>)}
        </div>
    </div>;
}