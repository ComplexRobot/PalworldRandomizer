import { type ReactNode, useId } from "react";
import type { ISettingOption } from "./ISettingOption.ts";
import { RowParts } from "./RowParts.tsx";
import { RowTexts } from "./RowTexts.tsx";
import type { SharedAttributes } from "./SharedAttributes.ts";

/** What the rows of a group of options show and do. */
interface IOptionRowsProperties<Name extends string> {
    /** What the user chooses here, which a screen reader tells as the name of the group. */
    readonly Label: string;

    /** The options in their order. */
    readonly Options: readonly ISettingOption<Name>[];

    /** The chosen option. */
    readonly Current: Name;

    /** Takes the option that the user chose. */
    readonly OnChoose: (name: Name) => void;
}

/** What the row of an option shows and does. */
interface IOptionRowProperties {
    /** The option. */
    readonly Option: ISettingOption<string>;

    /** The name that the radio buttons of the group share, by which the browser keeps them together. */
    readonly GroupName: string;

    /** Whether the option is the chosen one. */
    readonly IsChosen: boolean;

    /** Chooses the option. */
    readonly OnChoose: () => void;
}

/** The row of an option: its radio button, its name and its description, and the controls that belong to it. */
function OptionRow(properties: IOptionRowProperties): ReactNode {
    const { Label: label, IsDisabled: isDisabled, Parts: parts } = properties.Option;
    const buttonId = useId();
    const descriptionId = useId();
    const row: SharedAttributes = { "aria-label": label, "aria-describedby": descriptionId, disabled: isDisabled };
    return <div className="setting-row" data-disabled={isDisabled}>
        <div className="option-texts">
            <input type="radio" className="option-button" {...row} id={buttonId} name={properties.GroupName}
                checked={properties.IsChosen} onChange={properties.OnChoose} />
            <RowTexts Label={label} ControlId={buttonId} Description={properties.Option.Description}
                DescriptionId={descriptionId} ButtonWords={properties.Option.ButtonWords} />
        </div>
        {parts !== undefined && <div className="setting-control">
            <RowParts Row={row} Parts={parts} />
        </div>}
    </div>;
}

/** The rows of a group of options, of which one is always chosen. */
export function OptionRows<Name extends string>(properties: IOptionRowsProperties<Name>): ReactNode {
    const { Current: current, OnChoose: onChoose } = properties;
    const groupName = useId();
    return <div className="option-rows" role="radiogroup" aria-label={properties.Label}>
        {properties.Options.map(option => <OptionRow key={option.Name} Option={option} GroupName={groupName}
            IsChosen={option.Name === current} OnChoose={() => {
                onChoose(option.Name);
            }} />)}
    </div>;
}