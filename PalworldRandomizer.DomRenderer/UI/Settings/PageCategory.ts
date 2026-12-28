import type { RandomizerCategory } from "../Randomizer/RandomizerCategory.ts";
import type { SettingsCategory } from "./SettingsCategory.ts";

/** A category of any page that has categories, which also names the text of its title. */
export type PageCategory = RandomizerCategory | SettingsCategory;