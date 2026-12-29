import type { ReactNode } from "react";
import type { IRowTexts } from "../Settings/IRowTexts.ts";
import { SettingRow } from "../Settings/SettingRow.tsx";
import { WrappedTextBox } from "../Shared/WrappedTextBox.tsx";

/** What the row of an example shows. */
interface IExampleRowProperties extends IRowTexts {
    /** The example. */
    readonly Example: string;
}

/** A row like that of a setting, with an example in the place of the control, which the user can only read and copy. */
export function ExampleRow(properties: IExampleRowProperties): ReactNode {
    return <SettingRow Label={properties.Label} Description={properties.Description}
        ButtonWords={properties.ButtonWords}>
        {attributes => <div className="date-text">
            <WrappedTextBox {...attributes} value={properties.Example} readOnly />
        </div>}
    </SettingRow>;
}