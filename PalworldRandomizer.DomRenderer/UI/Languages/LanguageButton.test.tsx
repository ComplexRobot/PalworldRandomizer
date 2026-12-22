import Assert from "node:assert/strict";
import { afterEach, test } from "node:test";
import { act, cleanup, render, screen } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import Languages from "../../../PalworldRandomizer.Core/Metadata/Languages.yml";
import { AddPopovers, IsOpen } from "../PopUps/TestPopovers.ts";
import type { ISettingsCommands } from "../Settings/ISettingsCommands.ts";
import { NewSettings } from "../Settings/TestSettings.ts";
import { LanguageButton } from "./LanguageButton.tsx";

/** The list of the languages, which jsdom hides from assistive technology. */
function List(): HTMLElement {
    return screen.getByRole("menu", { hidden: true });
}

/** The rows of the list. */
function Rows(): readonly HTMLElement[] {
    return Array.from(List().querySelectorAll("button"));
}

/** The address of the one flag in the element. */
function FlagIn(element: Element): string | null {
    const flags = element.querySelectorAll("img");
    Assert.equal(flags.length, 1);
    return flags[0]?.getAttribute("src") ?? null;
}

/** The address of the flag on the button. */
function ButtonFlag(): string | null {
    return FlagIn(screen.getByRole("button", { name: "Language" }));
}

/** The names of the languages with a check mark. */
function CheckedNames(): readonly (string | undefined)[] {
    return Rows().filter(row => row.ariaChecked === "true").map(row => row.lastElementChild?.textContent);
}

/** Draws the button for the settings, which hold the language of the code. */
function DrawButton(code: string): ISettingsCommands {
    const settings = NewSettings(code);
    render(<LanguageButton Languages={Languages} Settings={settings} Texts={{ LanguageButtonName: "Language" }} />);
    return settings;
}

AddPopovers();
afterEach(cleanup);

await test("the list holds each language of the language file, in its order, with its flag and its name", () => {
    DrawButton("en");
    Assert.equal(IsOpen(List()), false);
    Assert.equal(List().getAttribute("aria-label"), "Language");
    Assert.deepEqual(Rows().map(row => row.lastElementChild?.textContent), Languages.map(language => language.name));
    Assert.deepEqual(Rows().map(FlagIn),
        Languages.map(language => `renderer/Pictures/Flags/${language.country}.png`));
});

await test("only the flag on the button loads before the list opens", () => {
    DrawButton("en");
    const [first, ...others] = Array.from(document.querySelectorAll("img"), flag => flag.getAttribute("loading"));
    Assert.equal(first, "eager");
    Assert.deepEqual(others, Languages.map(() => "lazy"));
});

await test("the button shows the flag of the saved language, and its row alone has the check mark", () => {
    DrawButton("fr");
    Assert.equal(ButtonFlag(), "renderer/Pictures/Flags/FR.png");
    Assert.deepEqual(CheckedNames(), ["Fran\u00E7ais"]);
});

await test("a saved code that the list does not hold shows English", () => {
    DrawButton("xx");
    Assert.equal(ButtonFlag(), "renderer/Pictures/Flags/US.png");
    Assert.deepEqual(CheckedNames(), ["English"]);
});

await test("a click on a row closes the list, chooses the language and moves the flag and the check mark", async () => {
    const settings = DrawButton("en");
    act(() => {
        List().togglePopover();
    });
    await userEvent.click(screen.getByText("Deutsch"));
    Assert.equal(IsOpen(List()), false);
    Assert.equal(settings.State.getState().Language, "de");
    Assert.equal(ButtonFlag(), "renderer/Pictures/Flags/DE.png");
    Assert.deepEqual(CheckedNames(), ["Deutsch"]);
});

await test("a change of the language changes only the rows that the check mark leaves and reaches", () => {
    const settings = DrawButton("fr");
    const observer = new MutationObserver(() => undefined);
    observer.observe(List(), { attributes: true, characterData: true, childList: true, subtree: true });
    act(() => {
        settings.ChooseLanguage("de");
    });
    const changed = observer.takeRecords().map(({ target }) => target.lastChild?.textContent);
    observer.disconnect();
    Assert.deepEqual(changed.sort(), ["Deutsch", "Fran\u00E7ais"]);
});