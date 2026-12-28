import type { PageName } from "../Pages/PageName.ts";
import { RandomizerCategories } from "../Randomizer/RandomizerCategory.ts";
import { SettingsCategories } from "./SettingsCategory.ts";

/** The categories of each page that has some. */
export const CategoriesOf = {
    RandomizerSettings: RandomizerCategories,
    Settings: SettingsCategories,
} as const satisfies Partial<Record<PageName, readonly [string, ...string[]]>>;