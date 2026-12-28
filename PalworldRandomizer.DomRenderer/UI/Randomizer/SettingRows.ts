import type { IRandomizerRow } from "./IRandomizerRow.ts";
import type { IRandomizerSetting } from "./IRandomizerSetting.ts";

/** The rows of the settings, in the order of their first settings. */
export function RowsOf(settings: readonly IRandomizerSetting[]): readonly IRandomizerRow[] {
    return Array.from(Map.groupBy(settings, setting => setting.Row),
        ([name, parts]) => ({ Name: name, Settings: parts }));
}