import Assert from "node:assert/strict";
import { afterEach, test } from "node:test";
import { cleanup, render, screen, within } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import EnglishTexts from "../../PalworldRandomizer.Core/Metadata/Locales/en.yml";
import type { LanguageTexts } from "./Languages/LanguageRules.ts";
import { LocalizedApp } from "./LocalizedApp.tsx";
import { AddPopovers } from "./PopUps/TestPopovers.ts";
import { LanguagesOf, NewSettings } from "./Settings/TestSettings.ts";
import { TabCommands } from "./Tabs/TabCommands.ts";
import type { Texts } from "./Texts/Texts.ts";
import { ToastCommands } from "./Toasts/ToastCommands.ts";

/** The texts of the languages of the tests, of which German lacks most. */
const _languageTexts: LanguageTexts = Object.fromEntries<Texts>([
    ["en", EnglishTexts],
    ["de", { NewTabPageName: "Neuer Tab", BrowserBuild: "Webseite", SearchPagesHint: "Seiten suchen" }],
]);

/** Draws the whole UI in the browser, in English and with one tab. */
function DrawApp(): void {
    const host = { BuildKind: "Browser", Window: null, ReportError: () => undefined } as const;
    render(<LocalizedApp Host={host} Version="1.2.3" Tabs={new TabCommands()} Toasts={new ToastCommands()}
        Settings={NewSettings("en")} Languages={LanguagesOf("en", "fr", "de")} LanguageTexts={_languageTexts} />);
}

/** The buttons at the end of the strip. */
function EndButtons(): readonly HTMLElement[] {
    const [end] = document.getElementsByClassName("strip-end");
    Assert.ok(end instanceof HTMLElement);
    return within(end).getAllByRole("button");
}

/** Clicks the settings button. */
async function ClickGear(): Promise<void> {
    const gear = EndButtons().at(-1);
    Assert.ok(gear);
    await userEvent.click(gear);
}

/** The name of each tab, with a star after that of the selected one. */
function TabNames(): readonly string[] {
    return screen.getAllByRole("tab")
        .map(tab => `${tab.querySelector(".tab-title")?.textContent ?? ""}${tab.ariaSelected === "true" ? "*" : ""}`);
}

/** The title of the page and the kind of the build, as the title row shows them. */
function TitleRowTexts(): readonly (string | undefined)[] {
    return [".title", ".build-kind"].map(selector => document.querySelector(selector)?.textContent);
}

AddPopovers();
afterEach(cleanup);

await test("a choice in the language list changes every text at once, and English fills the gaps", async () => {
    DrawApp();
    Assert.deepEqual([TabNames(), TitleRowTexts()], [["New Tab*"], ["New Tab", "Browser"]]);
    await userEvent.click(screen.getByText("Language de"));
    Assert.deepEqual([TabNames(), TitleRowTexts()], [["Neuer Tab*"], ["Neuer Tab", "Webseite"]]);
    Assert.ok(screen.getByRole("textbox", { name: "Seiten suchen" }));
    Assert.ok(screen.getByRole("button", { name: "Pal Spawn Editor" }));
});

await test("the settings button opens one tab with the Settings page and then selects it again", async () => {
    DrawApp();
    await ClickGear();
    Assert.deepEqual(TabNames(), ["New Tab", "Settings*"]);
    Assert.equal(TitleRowTexts()[0], "Settings");
    Assert.equal(screen.getByRole("heading").textContent, "Settings");
    await userEvent.click(screen.getByRole("button", { name: "New tab" }));
    Assert.deepEqual(TabNames(), ["New Tab", "Settings", "New Tab*"]);
    await ClickGear();
    Assert.deepEqual(TabNames(), ["New Tab", "Settings*", "New Tab"]);
});

await test("the language button and the settings button follow the strip, in this order and outside its list", () => {
    DrawApp();
    const buttons = EndButtons();
    Assert.deepEqual(buttons.map(button => button.getAttribute("aria-label")), ["Language", "Settings"]);
    const [first] = buttons;
    Assert.ok(first);
    Assert.equal(screen.getByRole("tablist").compareDocumentPosition(first), Node.DOCUMENT_POSITION_FOLLOWING);
});