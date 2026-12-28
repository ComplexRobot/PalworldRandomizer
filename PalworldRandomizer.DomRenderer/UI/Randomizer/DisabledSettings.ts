import type { IRandomizerRow } from "./IRandomizerRow.ts";
import type { IRandomizerSetting } from "./IRandomizerSetting.ts";
import { Holds } from "./SettingCondition.ts";
import type { SettingValues } from "./SettingValues.ts";

/** The names of the settings that have no effect while the settings have the values, which the page disables. */
export function DisabledSettings(settings: readonly IRandomizerSetting[], values: SettingValues): ReadonlySet<string> {
    return new Set(settings.filter(setting => Holds(setting.NoEffect, values))
        .map(setting => setting.Name));
}

/** Whether the row is disabled, which it is while every setting in it is among the names of the disabled ones. */
export function IsRowDisabled(row: IRandomizerRow, disabled: ReadonlySet<string>): boolean {
    return row.Settings.every(setting => disabled.has(setting.Name));
}