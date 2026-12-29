import Assert from "node:assert/strict";
import { render, screen } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import EnglishTexts from "../../../PalworldRandomizer.Core/Metadata/Locales/en.yml";
import type { IGameLists } from "../Host/IGameLists.js";
import { InHiddenCategory } from "../Pages/HiddenCategory.ts";
import type { IPageServices } from "../Pages/IPageServices.ts";
import { RandomizerSettingsPage } from "../Pages/RandomizerSettingsPage.tsx";
import { NewServices } from "../Pages/TestServices.ts";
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

    /** Opens Setup in the place of the action that fails the test. */
    readonly OnOpenSetup?: () => void;
}

/** Draws the category with the loaded game, or with none for null, and returns the settings. */
export function DrawMembers(category: RandomizerCategory, lists: IGameLists | null,
    changes: IMemberPageChanges = {}): IRandomizerCommands {
    const randomizer = NewRandomizer(changes.Values);
    randomizer.UseGameLists(lists);
    render(<RandomizerSettingsPage Category={category} Texts={EnglishTexts}
        Services={NewServices({ Randomizer: randomizer, ...changes.Services })}
        OnOpenSetup={changes.OnOpenSetup ?? Assert.fail} />);
    return randomizer;
}

/** The titles of the tiles that show, each with a star while it is on. */
export function StarredTitles(): readonly string[] {
    return Array.from(document.querySelectorAll(`.member-tile:not(${InHiddenCategory})`), tile => {
        const title = tile.querySelector(".member-title")?.textContent ?? "";
        return tile.getAttribute("aria-checked") === "true" ? `${title}*` : title;
    });
}

/** The dropdown for the order. */
export function OrderBox(): HTMLSelectElement {
    return screen.getByRole("combobox", { name: "Order" });
}

/** The button that opens the choice of the filters or closes it. */
export function FiltersButton(): HTMLElement {
    return screen.getByRole("button", { name: /^Filters/ });
}

/** Opens the choice of the filters or closes it. */
export async function ClickFilters(): Promise<void> {
    await userEvent.click(FiltersButton());
}

/** The names of the active filters, by the buttons that remove them. */
export function ActiveFilters(): readonly (string | undefined)[] {
    return screen.queryAllByRole("button", { name: /^Remove the filter/ })
        .map(button => button.getAttribute("aria-label")?.replace("Remove the filter: ", ""));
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
    return Array.from(document.querySelectorAll(`.group-button[aria-expanded="true"]:not(${InHiddenCategory})`),
        button => button.lastChild?.textContent);
}