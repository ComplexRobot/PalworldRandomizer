import Entries, { type ISettingEntry } from "../../../PalworldRandomizer.Core/Metadata/Settings.yaml";
import type { INumberLimits } from "../Shared/INumberLimits.ts";
import type { IRandomizerSetting } from "./IRandomizerSetting.ts";
import { RandomizerCategories, type RandomizerCategory } from "./RandomizerCategory.ts";

/** The category that shows the settings to which Settings.yaml gives none. */
const _otherSettings: RandomizerCategory = "AdditionalSettings";

/** The category of the entry, whose name the file writes with spaces. Throws when the page has none of that name. */
function CategoryOf(entry: ISettingEntry): RandomizerCategory {
    const name = entry.category?.replaceAll(" ", "") ?? _otherSettings;
    const category = RandomizerCategories.find(listed => listed === name);

    if (category === undefined) {
        throw new Error(`The page has no category ${name}, which the setting ${entry.name} names.`);
    }

    return category;
}

/** The limit that version 2.16.6 took for an unreadable number of the entry, or null when it took the default. */
function UnreadableOf(entry: ISettingEntry): keyof INumberLimits | null {
    if (entry.unreadable === undefined) {
        return null;
    }

    return entry.unreadable === "min" ? "Least" : "Greatest";
}

/** The settings of the randomizer in the order in which the page shows them. */
export const RandomizerSettings: readonly IRandomizerSetting[] = Entries.map(entry => ({
    Name: entry.name,
    Type: entry.type,
    Default: entry.default,
    Least: entry.min ?? null,
    Greatest: entry.max ?? null,
    Unit: entry.unit ?? null,
    Choices: entry.values ?? null,
    Category: CategoryOf(entry),
    Group: entry.group ?? null,
    Row: entry.row ?? entry.name,
    Control: entry.control ?? null,
    RangeStart: entry.rangeStart ?? null,
    Cap: entry.cap ?? null,
    Substitute: entry.substitute ?? null,
    Places: entry.places ?? null,
    IsStrict: entry.strict ?? false,
    Unreadable: UnreadableOf(entry),
    NoEffect: entry.noEffect ?? [],
}));