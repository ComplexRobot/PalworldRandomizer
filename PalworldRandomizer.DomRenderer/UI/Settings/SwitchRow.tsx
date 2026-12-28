import type { ReactNode } from "react";
import { Switch } from "../Shared/Switch.tsx";
import type { IRowLook } from "./IRowLook.ts";
import type { IRowPart } from "./IRowPart.ts";
import { RowParts } from "./RowParts.tsx";
import { SettingRow } from "./SettingRow.tsx";

/** What the row of a setting with a switch shows and does. */
interface ISwitchRowProperties extends Required<IRowLook> {
    /** Whether the setting is on. */
    readonly IsOn: boolean;

    /** Takes whether the user turned the setting on or off. */
    readonly OnSwitch: (isOn: boolean) => void;

    /** The controls before the switch, such as the number that counts while the setting is on. */
    readonly Parts?: readonly IRowPart[];
}

/** The row of a setting that is on or off. The switch comes last, so that the switches of all rows line up. */
export function SwitchRow(properties: ISwitchRowProperties): ReactNode {
    const { IsOn: isOn, OnSwitch: onSwitch, Parts: parts, ...look } = properties;
    return <SettingRow {...look}>
        {attributes => <div className="switched-parts">
            {parts !== undefined && <RowParts Row={attributes} Parts={parts} />}
            <Switch {...attributes} IsOn={isOn} OnSwitch={onSwitch} />
        </div>}
    </SettingRow>;
}