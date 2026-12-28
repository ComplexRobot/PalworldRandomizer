import type { ReactNode } from "react";
import type { IRowLook } from "./IRowLook.ts";
import { SettingRow } from "./SettingRow.tsx";

/** What the row of a setting with a dropdown shows and does. */
interface IChoiceRowProperties<Choice extends string> extends IRowLook {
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
    const { Choices: choices, Current: current, NameOf: nameOf, OnChoose: onChoose, ...look } = properties;
    return <SettingRow {...look}>
        {attributes => <select {...attributes} className="select-box" value={current} onChange={event => {
            choices.filter(choice => choice === event.target.value).forEach(onChoose);
        }}>
            {choices.map(choice => <option key={choice} value={choice}>{nameOf(choice)}</option>)}
        </select>}
    </SettingRow>;
}