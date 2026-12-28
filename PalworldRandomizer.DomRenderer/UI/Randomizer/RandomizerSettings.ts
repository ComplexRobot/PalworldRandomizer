import Groups, {
    type ISettingEntry, type ISettingGroup,
} from "../../../PalworldRandomizer.Core/Metadata/Settings.yaml";
import type { INumberLimits } from "../Shared/INumberLimits.ts";
import type { IRandomizerSetting } from "./IRandomizerSetting.ts";
import type { MemberKind } from "./MemberKind.ts";
import { CategoryOf, type RandomizerCategory } from "./RandomizerCategory.ts";

/** The limit that version 2.16.6 took for an unreadable number of the entry, or null when it took the default. */
function UnreadableOf(entry: ISettingEntry): keyof INumberLimits | null {
    if (entry.unreadable === undefined) {
        return null;
    }

    return entry.unreadable === "min" ? "Least" : "Greatest";
}

/** The setting of the entry, which stands in the group of its category. */
function SettingOf(entry: ISettingEntry, group: ISettingGroup): IRandomizerSetting {
    return {
        Name: entry.name,
        Type: entry.type,
        Default: entry.default,
        Least: entry.min ?? null,
        Greatest: entry.max ?? null,
        Unit: entry.unit ?? null,
        Choices: entry.values ?? null,
        Category: CategoryOf(group),
        MemberKind: group.members ?? null,
        Group: entry.group ?? null,
        Row: entry.row ?? entry.name,
        Control: entry.control ?? null,
        RangeStart: entry.rangeStart ?? null,
        Cap: entry.cap ?? null,
        Substitute: entry.substitute ?? null,
        Places: entry.places ?? null,
        IsStrict: entry.strict ?? false,
        Unreadable: UnreadableOf(entry),
        KeptArea: entry.keptArea ?? null,
        NoEffect: entry.noEffect ?? [],
    };
}

/** The settings of the randomizer in the order in which the page shows them. */
export const RandomizerSettings: readonly IRandomizerSetting[] = Groups.flatMap(group =>
    group.settings.map(entry => SettingOf(entry, group)));

/** The settings of the category, in their order. */
export function SettingsOf(category: RandomizerCategory): readonly IRandomizerSetting[] {
    return RandomizerSettings.filter(setting => setting.Category === category);
}

/** What the members of the settings of the category are, or null for a category whose settings have none. */
export function MemberKindOf(category: RandomizerCategory): MemberKind | null {
    return SettingsOf(category)[0]?.MemberKind ?? null;
}