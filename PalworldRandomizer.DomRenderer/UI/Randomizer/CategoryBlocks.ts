import type { IRandomizerSetting } from "./IRandomizerSetting.ts";
import type { IRowBlock } from "./IRowBlock.ts";
import { RowsOf } from "./SettingRows.ts";

/** What a category with these settings shows, in their order. */
export function CategoryBlocks(settings: readonly IRandomizerSetting[]): readonly IRowBlock[] {
    return Array.from(Map.groupBy(RowsOf(settings), row => row.Group ?? row.Name),
        ([name, block]) => ({ Name: name, IsGroup: block.some(row => row.Group === name), Rows: block }));
}