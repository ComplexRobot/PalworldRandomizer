import type { ReactNode } from "react";
import { SettingRow } from "../Settings/SettingRow.tsx";
import { WrappedTextBox } from "../Shared/WrappedTextBox.tsx";

/** What the row of an example shows. */
interface IExampleRowProperties {
    /** The label of the example. */
    readonly Label: string;

    /** What the example is one of. */
    readonly Description: string;

    /** The example. */
    readonly Example: string;
}

/** A row like that of a setting, with an example in the place of the control, which the user can only read and copy. */
export function ExampleRow(properties: IExampleRowProperties): ReactNode {
    return <SettingRow Label={properties.Label} Description={properties.Description}>
        {attributes => <div className="date-text">
            <WrappedTextBox {...attributes} value={properties.Example} readOnly />
        </div>}
    </SettingRow>;
}