import type { SettingCondition } from "../../../PalworldRandomizer.Core/Metadata/Settings.yaml";
import type { SettingValues } from "./SettingValues.ts";

export type { SettingCondition } from "../../../PalworldRandomizer.Core/Metadata/Settings.yaml";

/** Whether the condition is a list of conditions. */
function IsList(condition: SettingCondition): condition is readonly SettingCondition[] {
    return Array.isArray(condition);
}

/** Whether the condition holds while the settings have the values. */
export function Holds(condition: SettingCondition, values: SettingValues): boolean {
    return IsList(condition) ? condition.some(part => Holds(part, values))
        : Object.entries(condition).every(([name, wanted]) => typeof wanted === "object"
            ? !Holds(wanted, values) : values[name] === wanted);
}