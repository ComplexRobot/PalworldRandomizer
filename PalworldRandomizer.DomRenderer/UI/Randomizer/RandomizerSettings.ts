import Entries from "../../../PalworldRandomizer.Core/Metadata/Settings.yaml";
import type { IRandomizerSetting } from "./IRandomizerSetting.ts";

/** The settings of the randomizer in the order in which the page shows them. */
export const RandomizerSettings: readonly IRandomizerSetting[] = Entries.map(entry => ({
    Name: entry.name,
    Type: entry.type,
    Default: entry.default,
    Least: entry.min ?? null,
    Greatest: entry.max ?? null,
    Unit: entry.unit ?? null,
    Choices: entry.values ?? null,
    Category: entry.category ?? null,
    Group: entry.group ?? null,
    Row: entry.row ?? entry.name,
    Control: entry.control ?? null,
    RangeStart: entry.rangeStart ?? null,
    Cap: entry.cap ?? null,
    Substitute: entry.substitute ?? null,
    Places: entry.places ?? null,
    IsStrict: entry.strict ?? false,
    Unreadable: entry.unreadable ?? null,
    NoEffect: entry.noEffect ?? [],
}));