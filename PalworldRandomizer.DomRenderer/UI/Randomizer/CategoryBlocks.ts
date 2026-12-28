import type { IRandomizerSetting } from "./IRandomizerSetting.ts";
import type { IRowBlock } from "./IRowBlock.ts";
import type { RandomizerCategory } from "./RandomizerCategory.ts";
import { RowsOf } from "./SettingRows.ts";

/** The category that shows the settings to which Settings.yaml gives none. */
const _otherSettings: RandomizerCategory = "AdditionalSettings";

/** The category of the page that shows the setting. Settings.yaml writes it with spaces. */
function CategoryOf(setting: IRandomizerSetting): string {
    return setting.Category?.replaceAll(" ", "") ?? _otherSettings;
}

/** What the category shows, in the order of the settings in the list. */
export function CategoryBlocks(settings: readonly IRandomizerSetting[],
    category: RandomizerCategory): readonly IRowBlock[] {
    const rows = RowsOf(settings.filter(setting => CategoryOf(setting) === category));
    return Array.from(Map.groupBy(rows, row => row.Group ?? row.Name),
        ([name, block]) => ({ Name: name, IsGroup: block.some(row => row.Group === name), Rows: block }));
}