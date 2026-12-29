import Assert from "node:assert/strict";
import { render, screen } from "@testing-library/react";
import EnglishTexts from "../../../PalworldRandomizer.Core/Metadata/Locales/en.yml";
import { RandomizerSettingsPage } from "../Pages/RandomizerSettingsPage.tsx";
import { NewServices } from "../Pages/TestServices.ts";
import { MoreName } from "../Settings/TestDescriptionButtons.ts";
import { NewGroupsViews } from "./GroupsViews.ts";
import type { IRandomizerCommands } from "./IRandomizerCommands.ts";
import type { RandomizerCategory } from "./RandomizerCategory.ts";
import type { SettingValues } from "./SettingValues.ts";
import { NewRandomizer } from "./TestRandomizerStore.ts";

/** The accessible name of the lower end of a range that is 1 to 3 at first. */
export const GroupMinimum = "Randomized Group Size: Minimum";

/** The accessible name of the upper end of the range. */
export const GroupMaximum = "Randomized Group Size: Maximum";

/** The names of the buttons of the cut descriptions among the groups of characters. */
export const TowerButtons: readonly string[] = ["Tower Bosses", "Tower Humans"].map(MoreName);

/**
 * Draws the category while the settings have the default values with the changes, and returns the settings. Each saved
 * text joins the list.
 */
export function DrawCategory(category: RandomizerCategory, changes: SettingValues = {},
    texts: string[] = []): IRandomizerCommands {
    const randomizer = NewRandomizer(changes, texts);
    render(<RandomizerSettingsPage Category={category} Services={NewServices({ Randomizer: randomizer })}
        Texts={EnglishTexts} Views={NewGroupsViews()} OnOpenSetup={Assert.fail} />);
    return randomizer;
}

/** The number box with the accessible name. */
export function Box(name: string): HTMLInputElement {
    return screen.getByLabelText<HTMLInputElement>(name);
}