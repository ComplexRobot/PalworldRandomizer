import Assert from "node:assert/strict";
import { afterEach, test } from "node:test";
import { act, cleanup, render, screen } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import Languages from "../../../PalworldRandomizer.Core/Metadata/Languages.yml";
import EnglishTexts from "../../../PalworldRandomizer.Core/Metadata/Locales/en.yml";
import { AddPopovers, List, Rows } from "../PopUps/TestPopovers.ts";
import type { ISettingsCommands } from "../Settings/ISettingsCommands.ts";
import { NewSettings } from "../Settings/TestSettings.ts";
import { TextOf } from "../Texts/Texts.ts";
import { LanguageButton } from "./LanguageButton.tsx";
import { LanguageSection } from "./LanguageSection.tsx";

/** The dropdown. */
function Dropdown(): HTMLSelectElement {
    return screen.getByRole("combobox", { name: "Language" });
}

/** The code of the language in the dropdown, and the address of the flag on the button. */
function ShownLanguages(): readonly (string | null | undefined)[] {
    const button = screen.getByRole("button", { name: "Language" });
    return [Dropdown().value, button.querySelector("img")?.getAttribute("src")];
}

/** Draws the language button and the section for the settings, which hold the language of the code. */
function DrawBoth(code: string): ISettingsCommands {
    const settings = NewSettings(code);
    render(<>
        <LanguageButton Languages={Languages} Settings={settings} Texts={EnglishTexts} />
        <LanguageSection Languages={Languages} Settings={settings} Texts={EnglishTexts} />
    </>);
    return settings;
}

AddPopovers();
afterEach(cleanup);

await test("the dropdown holds each language by its own name, and its label and its description belong to it", () => {
    DrawBoth("en");
    const options = Array.from(Dropdown().options);
    Assert.deepEqual(options.map(option => [option.value, option.lang, option.textContent]),
        Languages.map(({ code, name }) => [code, code, name]));
    const description = TextOf(EnglishTexts, "LanguageDescription");
    Assert.ok(screen.getByRole("combobox", { name: "Language", description }) === Dropdown());
});

await test("a choice in the dropdown changes the button, and a choice in its list the dropdown", async () => {
    const settings = DrawBoth("en");
    await userEvent.selectOptions(Dropdown(), "Deutsch");
    Assert.equal(settings.State.getState().Language, "de");
    Assert.deepEqual(ShownLanguages(), ["de", "Assets/Pictures/Flags/DE.png"]);
    act(() => {
        List().togglePopover();
    });
    const french = Rows().find(row => row.textContent.includes("Fran\u00E7ais"));
    Assert.ok(french);
    await userEvent.click(french);
    Assert.deepEqual(ShownLanguages(), ["fr", "Assets/Pictures/Flags/FR.png"]);
});

await test("a saved code that the list does not hold shows English in both", () => {
    DrawBoth("xx");
    Assert.deepEqual(ShownLanguages(), ["en", "Assets/Pictures/Flags/US.png"]);
});