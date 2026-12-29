import Assert from "node:assert/strict";
import { render, screen } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import EnglishTexts from "../../../PalworldRandomizer.Core/Metadata/Locales/en.yml";
import type { IGameLists } from "../Host/IGameLists.js";
import type { IPageServices } from "../Pages/IPageServices.ts";
import { RandomizerSettingsPage } from "../Pages/RandomizerSettingsPage.tsx";
import { NewServices } from "../Pages/TestServices.ts";
import { NewGroupsViews } from "./GroupsViews.ts";
import type { IRandomizerCommands } from "./IRandomizerCommands.ts";
import type { RandomizerCategory } from "./RandomizerCategory.ts";
import type { SettingValues } from "./SettingValues.ts";
import { NewRandomizer } from "./TestRandomizerStore.ts";

/** What a test changes of the page with the lists. */
interface IMemberPageChanges {
    /** The changes of the default values. */
    readonly Values?: SettingValues;

    /** The changes of the services. */
    readonly Services?: Partial<IPageServices>;
}

/** Draws the category with the loaded game, and returns the settings. */
export function DrawMembers(category: RandomizerCategory, lists: IGameLists,
    changes: IMemberPageChanges = {}): IRandomizerCommands {
    const randomizer = NewRandomizer(changes.Values);
    randomizer.UseGameLists(lists);
    render(<RandomizerSettingsPage Category={category} Texts={EnglishTexts} Views={NewGroupsViews()}
        Services={NewServices({ Randomizer: randomizer, ...changes.Services })} OnOpenSetup={Assert.fail} />);
    return randomizer;
}

/** The titles of the tiles that show, each with a star while it is on. */
export function TitlesOn(): readonly string[] {
    return Array.from(document.querySelectorAll(".member-tile:not([hidden] *)"), tile => {
        const title = tile.querySelector(".member-title")?.textContent ?? "";
        return tile.getAttribute("aria-checked") === "true" ? `${title}*` : title;
    });
}

/** Opens the choice of the filters or closes it. */
export async function ClickFilters(): Promise<void> {
    await userEvent.click(screen.getByRole("button", { name: /^Filters/ }));
}

/** Turns the order around. */
export async function ClickReverse(): Promise<void> {
    await userEvent.click(screen.getByRole("checkbox", { name: "Reverse the order" }));
}

/** The button for the value of a filter, whatever the user chose for it. */
export function ValueButton(name: string): HTMLElement {
    const names = [`No filter for ${name}`, `Showing ${name}`, `Hiding ${name}`];
    return screen.getByRole("button", { name: text => names.includes(text) });
}

/** Clicks the value of a filter: from nothing to included, to excluded and back to nothing. */
export async function ClickValue(name: string): Promise<void> {
    await userEvent.click(ValueButton(name));
}

/** The names of the open groups. */
export function OpenedGroups(): readonly (string | null | undefined)[] {
    return Array.from(document.querySelectorAll(".group-button[aria-expanded=\"true\"]:not([hidden] *)"),
        button => button.lastChild?.textContent);
}