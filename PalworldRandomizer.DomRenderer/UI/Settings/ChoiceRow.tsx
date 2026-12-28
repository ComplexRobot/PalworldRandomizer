import type { ReactNode } from "react";
import { SettingRow } from "./SettingRow.tsx";

/** What the row of a setting with a dropdown shows and does. */
interface IChoiceRowProperties<Choice extends string> {
    /** The label of the dropdown. */
    readonly Label: string;

    /** What the setting does. */
    readonly Description: string;

    /** Whether the setting has no effect now, so that the row is gray and the dropdown is disabled. */
    readonly IsDisabled?: boolean;

    /** The choices in the order of the dropdown. */
    readonly Choices: readonly Choice[];

    /** The choice that the dropdown shows. */
    readonly Current: Choice;

    /** The name of a choice, as the user reads it. */
    readonly NameOf: (choice: Choice) => string;

    /** Takes the choice of the user. */
    readonly OnChoose: (choice: Choice) => void;
}

/** The row of a setting that has one of a few values, with a dropdown for them. */
export function ChoiceRow<Choice extends string>(properties: IChoiceRowProperties<Choice>): ReactNode {
    const { Choices: choices, IsDisabled: isDisabled = false, OnChoose: onChoose } = properties;
    return <SettingRow Label={properties.Label} Description={properties.Description} IsDisabled={isDisabled}>
        {attributes => <select {...attributes} className="select-box" value={properties.Current} onChange={event => {
            choices.filter(choice => choice === event.target.value).forEach(onChoose);
        }}>
            {choices.map(choice => <option key={choice} value={choice}>{properties.NameOf(choice)}</option>)}
        </select>}
    </SettingRow>;
}