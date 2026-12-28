import Groups, { type ISettingGroup } from "../../../PalworldRandomizer.Core/Metadata/Settings.yaml";

/** The category of the group, whose name the file writes with spaces. */
export function CategoryOf(group: ISettingGroup): string {
    return group.category.replaceAll(" ", "");
}

/** The categories of the page Randomizer Settings, in the order of its list. The page opens with the first one. */
export const RandomizerCategories: readonly [string, ...string[]] = [
    CategoryOf(Groups[0]), ...Groups.slice(1).map(CategoryOf),
];

/** A category of the page Randomizer Settings. */
export type RandomizerCategory = (typeof RandomizerCategories)[number];