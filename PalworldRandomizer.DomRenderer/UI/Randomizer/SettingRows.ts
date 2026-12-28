import type { IRandomizerRow } from "./IRandomizerRow.ts";
import type { IRandomizerSetting } from "./IRandomizerSetting.ts";
import { SettingNamed } from "./SettingNamed.ts";

/** The rows of the settings, in the order of their first settings. */
export function RowsOf(settings: readonly IRandomizerSetting[]): readonly IRandomizerRow[] {
    return Array.from(Map.groupBy(settings, setting => setting.Row),
        ([name, parts]) => ({ Name: name, Group: SettingNamed(parts, name).Group, Settings: parts }));
}