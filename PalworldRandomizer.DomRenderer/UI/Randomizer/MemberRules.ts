import type { IRandomizerSetting } from "./IRandomizerSetting.ts";
import type { SettingValues } from "./SettingValues.ts";

/** Whether a member is on: as the switch of its group is, unless it is one of the changed members of the group. */
export function IsMemberOn(isGroupOn: boolean, changed: ReadonlySet<string>, name: string): boolean {
    return isGroupOn !== changed.has(name);
}

/**
 * The areas that stay as they are in the game while the settings have the values, each by its key with the internal
 * name of the setting that keeps it.
 */
export function KeptAreas(settings: readonly IRandomizerSetting[],
    values: SettingValues): ReadonlyMap<string, string> {
    return new Map(settings.flatMap(({ Name: name, KeptArea: area }) =>
        area !== null && values[name] === true ? [[area, name] as const] : []));
}