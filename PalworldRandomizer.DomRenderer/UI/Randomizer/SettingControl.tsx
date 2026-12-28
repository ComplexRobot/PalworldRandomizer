import type { ComponentProps, ReactNode } from "react";
import type { LabeledControl } from "../Settings/LabeledControl.ts";
import { NumberBox } from "../Shared/NumberBox.tsx";
import { Switch } from "../Shared/Switch.tsx";
import type { IRandomizerSetting } from "./IRandomizerSetting.ts";
import type { IRandomizerView } from "./IRandomizerView.ts";
import { RandomizerSettings } from "./RandomizerSettings.ts";
import { RarityWeights } from "./RarityWeights.tsx";
import { LimitsOf } from "./SettingLimits.ts";
import type { SettingValue } from "./SettingValue.ts";
import { NumberIn } from "./SettingValues.ts";

/** What the control of a setting shows and does. */
interface ISettingControlProperties {
    /** The setting, which has no choices. */
    readonly Setting: IRandomizerSetting;

    /** The values of the settings, and where a change goes. */
    readonly View: IRandomizerView;

    /** The attributes that the row gives the control. */
    readonly Attributes: LabeledControl;
}

/** The control for the kind of value that the setting has: a switch, the editor of the weights or a number box. */
export function SettingControl(properties: ISettingControlProperties): ReactNode {
    const { Setting: setting, View: view, Attributes: attributes } = properties;
    const value = view.Values[setting.Name];

    /** Gives the setting the new value. */
    function Change(changed: SettingValue): void {
        view.OnChange(setting.Name, changed);
    }

    if (typeof value === "boolean") {
        return <Switch {...attributes} IsOn={value} OnSwitch={Change} />;
    }

    const limits = LimitsOf(RandomizerSettings, setting, view.Values);

    if (typeof value === "object") {
        return <RarityWeights {...attributes} {...limits} Weights={value} Rarities={setting.Places ?? []}
            Texts={view.Texts} OnChange={Change} />;
    }

    const unit: Pick<ComponentProps<typeof NumberBox>, "Unit"> = setting.Unit === null ? {} : { Unit: setting.Unit };
    return <NumberBox {...attributes} {...limits} {...unit} IsDecimal={setting.Type === "decimal"}
        Value={NumberIn(view.Values, setting.Name)} OnChange={Change} />;
}