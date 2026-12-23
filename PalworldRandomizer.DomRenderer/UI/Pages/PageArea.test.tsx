import Assert from "node:assert/strict";
import { afterEach, test } from "node:test";
import { act, cleanup, render, screen } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import EnglishTexts from "../../../PalworldRandomizer.Core/Metadata/Locales/en.yml";
import { SelectedTab } from "../Tabs/SelectedTab.ts";
import { TabCommands } from "../Tabs/TabCommands.ts";
import { PageArea } from "./PageArea.tsx";

/** The title of each page of the app in English, in the order of the New Tab page. */
const _titles: readonly string[] = [
    "Pal Spawn Randomizer Settings", "Pal Spawn Randomizer Generate", "Pal Spawn Editor", "Settings",
];

/** The one visible search box. */
function SearchBox(): HTMLInputElement {
    return screen.getByRole("textbox", { name: "Search pages" });
}

/** The text of each element of the class that shows, in their order. */
function TextsOf(className: string): readonly string[] {
    return screen.queryAllByRole("button").flatMap(button => Array.from(button.getElementsByClassName(className)))
        .map(element => element.textContent);
}

/** The titles on the page buttons that show, in their order. */
function ButtonTitles(): readonly string[] {
    return TextsOf("page-button-title");
}

/** Draws the page area of a window with one tab. */
function DrawPages(): TabCommands {
    const tabs = new TabCommands();
    render(<PageArea Tabs={tabs} Texts={EnglishTexts} />);
    return tabs;
}

afterEach(cleanup);

await test("each tab keeps the text of its search box, and only the page of the selected tab shows", async () => {
    const tabs = DrawPages();
    await userEvent.type(SearchBox(), "pal");
    act(() => {
        tabs.Add();
    });
    Assert.equal(SearchBox().value, "");
    act(() => {
        tabs.SelectAt(0);
    });
    Assert.equal(SearchBox().value, "pal");
});

await test("the New Tab page offers each page with its symbol, its title and its description, in order", () => {
    DrawPages();
    Assert.deepEqual(ButtonTitles(), _titles);
    Assert.deepEqual(TextsOf("symbol"), ["\uF587", "\uEF36", "\uF2EF", "\uF6A9"]);
    Assert.deepEqual(TextsOf("page-button-description"), [
        "Choose areas and configure a randomization template.",
        "Order templates, resolve overlaps and generate PalSchema files.",
        "Inspect and edit spawn tables as YAML or JSON.",
        "Set up game files, language, appearance and the text editor.",
    ]);
});

await test("a page button goes by its title, and its description says more", () => {
    DrawPages();
    const button = screen.getByRole("button", { name: "Pal Spawn Editor" });
    const description = document.getElementById(button.getAttribute("aria-describedby") ?? "");
    Assert.equal(description?.textContent, "Inspect and edit spawn tables as YAML or JSON.");
});

await test("a click gives the search box the focus, and typing narrows the buttons until it is empty", async () => {
    DrawPages();
    await userEvent.click(SearchBox());
    Assert.equal(document.activeElement, SearchBox());
    await userEvent.keyboard("edit");
    Assert.equal(SearchBox().value, "edit");
    Assert.deepEqual(ButtonTitles(), ["Pal Spawn Editor"]);
    await userEvent.clear(SearchBox());
    Assert.deepEqual(ButtonTitles(), _titles);
});

await test("the search box asks for no spelling check, no corrections and no completions", () => {
    DrawPages();
    const box = SearchBox();
    Assert.equal(box.getAttribute("spellcheck"), "false");
    Assert.equal(box.getAttribute("autocorrect"), "off");
    Assert.equal(box.getAttribute("autocomplete"), "off");
});

await test("a search that no page matches shows a text that says so and no button", async () => {
    DrawPages();
    Assert.equal(screen.queryByText("No page matches the search."), null);
    await userEvent.type(SearchBox(), "no such page");
    Assert.deepEqual(screen.queryAllByRole("button"), []);
    Assert.ok(screen.getByText("No page matches the search."));
});

await test("a change of the language searches the pages again by their titles in it", async () => {
    const tabs = new TabCommands();
    const { rerender: drawAgain } = render(<PageArea Tabs={tabs} Texts={EnglishTexts} />);
    await userEvent.type(SearchBox(), "einstellungen");
    Assert.deepEqual(ButtonTitles(), []);
    drawAgain(<PageArea Tabs={tabs} Texts={{ ...EnglishTexts, SettingsPageName: "Einstellungen" }} />);
    Assert.deepEqual(ButtonTitles(), ["Einstellungen"]);
});

await test("a click on a page button opens its page in the same tab, with no way back", async () => {
    const tabs = DrawPages();
    await userEvent.click(screen.getByRole("button", { name: "Pal Spawn Editor" }));
    const state = tabs.State.getState();
    Assert.equal(state.Tabs.length, 1);
    Assert.equal(state.SelectedId, 1);
    Assert.equal(SelectedTab(state).Page.Name, "SpawnEditor");
    Assert.deepEqual(SelectedTab(state).Page.History.Behind, []);
    Assert.equal(screen.getByRole("tabpanel").textContent, "");
    Assert.equal(screen.queryByRole("textbox"), null);
});