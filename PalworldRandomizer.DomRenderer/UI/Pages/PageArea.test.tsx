import Assert from "node:assert/strict";
import { afterEach, mock, test } from "node:test";
import { act, cleanup, render, screen, within } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import { flushSync } from "react-dom";
import EnglishTexts from "../../../PalworldRandomizer.Core/Metadata/Locales/en.yml";
import { NewLicenses } from "../Licenses/TestLicenses.ts";
import { OpenCategory } from "../Settings/CategoryRules.ts";
import { DoubleClick, DoubleClickPointers } from "../Shared/TestClicks.ts";
import { HasFocus } from "../Shared/TestFocus.ts";
import { AddLayout } from "../Shared/TestLayout.ts";
import { RunOnTouchScreen } from "../Shared/TestSystem.ts";
import { SelectedTab } from "../Tabs/SelectedTab.ts";
import { TabCommands } from "../Tabs/TabCommands.ts";
import { NotedTexts } from "../Texts/TestTexts.ts";
import { TestPageArea } from "./TestPageArea.tsx";
import { NewServices } from "./TestServices.ts";

/** The title of each page of the app in English, in the order of the New Tab page. */
const _titles: readonly string[] = [
    "Pal Spawn Randomizer Settings", "Pal Spawn Randomizer Generate", "Pal Spawn Editor", "Settings",
];

/** The name of the hint in a search box, which each drawn New Tab page reads once. */
const _hintName = "SearchPagesHint";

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
    render(TestPageArea(tabs));
    return tabs;
}

AddLayout();
afterEach(cleanup);

await test("each tab keeps the text of its search box, and only the page of the selected tab shows", async () => {
    const tabs = DrawPages();
    await userEvent.type(SearchBox(), "pal");
    act(() => {
        // The search box loses the focus here. user-event then raises its change in an act of its own, and React warns
        // about that one unless it draws the new tab inside this one.
        flushSync(() => {
            tabs.Add();
        });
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
    Assert.ok(HasFocus(SearchBox()));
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

await test("a search that no page matches shows no button but a text, whose element was there before", async () => {
    DrawPages();
    const text = screen.getByRole("status");
    Assert.equal(text.textContent, "");
    await userEvent.type(SearchBox(), "no such page");
    Assert.equal(screen.queryAllByRole("button").length, 0);
    Assert.equal(text.textContent, "No page matches the search.");
    Assert.ok(screen.getByRole("status") === text);
});

await test("a change of the language searches the pages again by their titles in it", async () => {
    const tabs = new TabCommands();
    const { rerender: drawAgain } = render(TestPageArea(tabs));
    await userEvent.type(SearchBox(), "einstellungen");
    Assert.deepEqual(ButtonTitles(), []);
    drawAgain(TestPageArea(tabs, { ...EnglishTexts, SettingsPageName: "Einstellungen" }));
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
    Assert.ok(screen.getByRole("region", { name: "Spawn areas" }));
    Assert.ok(screen.queryByRole("textbox") === null);
});

await test("the second click on a page button does nothing in the page that opened", () => {
    DoubleClickPointers.forEach(pointer => {
        const tabs = DrawPages();
        DoubleClick(pointer, screen.getByRole("button", { name: "Settings" }),
            () => screen.getByRole("button", { name: "Licenses" }));
        const { Name: name, History: history } = SelectedTab(tabs.State.getState()).Page;
        Assert.deepEqual([name, history.Current.Category, history.Behind], ["Settings", "Setup", []]);
        cleanup();
    });
});

await test("a new page has the focus in its search box or on itself, and a tab where the user left it", async () => {
    const tabs = DrawPages();
    const button = screen.getByRole("button", { name: "Settings" });
    button.focus();
    act(() => {
        tabs.Add();
    });
    Assert.ok(HasFocus(SearchBox()));
    await userEvent.click(screen.getByRole("button", { name: "Pal Spawn Editor" }));
    Assert.ok(HasFocus(screen.getByRole("tabpanel")));
    act(() => {
        tabs.SelectAt(0);
    });
    Assert.ok(HasFocus(button));
});

await test("a page whose last control no longer takes the focus takes it itself", () => {
    const tabs = DrawPages();
    const button = screen.getByRole<HTMLButtonElement>("button", { name: "Settings" });
    button.focus();
    act(() => {
        tabs.Add();
    });
    button.disabled = true;
    act(() => {
        tabs.SelectAt(0);
    });
    Assert.ok(HasFocus(screen.getByRole("tabpanel")));
});

await test("on a touch screen each page takes the focus itself and not in its search box", context => {
    const matchMedia = RunOnTouchScreen(context);
    const tabs = DrawPages();
    Assert.ok(HasFocus(screen.getByRole("tabpanel")));
    SearchBox().focus();
    act(() => {
        tabs.Add();
    });
    Assert.ok(HasFocus(screen.getByRole("tabpanel")));
    act(() => {
        tabs.SelectAt(0);
    });
    Assert.ok(HasFocus(screen.getByRole("tabpanel")));
    Assert.deepEqual(matchMedia.mock.calls[0]?.arguments, ["(pointer: coarse)"]);
});

await test("a new page starts at its top, also in the tab of a page that the user scrolled", () => {
    const tabs = DrawPages();
    screen.getByRole("tabpanel").scrollTop = 40;
    act(() => {
        tabs.Add();
    });
    Assert.equal(screen.getByRole("tabpanel").scrollTop, 0);
    act(() => {
        tabs.SelectAt(0);
        tabs.OpenPage(1, "Settings");
    });
    Assert.equal(screen.getByRole("tabpanel").scrollTop, 0);
});

await test("the page area comes into view when a tab is selected, unless the window stays in place", context => {
    const scroll = context.mock.method(Element.prototype, "scrollIntoView");
    const tabs = DrawPages();
    act(() => {
        tabs.Add();
        tabs.Select(1, true);
    });
    const [shown] = scroll.mock.calls;
    const options: ScrollIntoViewOptions = { block: "nearest" };
    Assert.equal(scroll.mock.callCount(), 1);
    Assert.ok(shown);
    Assert.ok(shown.this === document.querySelector(".page-area"));
    Assert.deepEqual(shown.arguments, [options]);
    act(() => {
        tabs.Select(2, true);
        tabs.SearchIn(2, "pal");
    });
    Assert.equal(scroll.mock.callCount(), 1);
    act(() => {
        tabs.Select(2);
    });
    Assert.equal(scroll.mock.callCount(), 2);
});

await test("a letter in a search box draws the page of no other tab", () => {
    const names: (string | symbol)[] = [];
    const tabs = new TabCommands();
    tabs.Add();
    render(TestPageArea(tabs, NotedTexts(names)));
    Assert.equal(names.filter(name => name === _hintName).length, 2);
    act(() => {
        tabs.SearchIn(2, "p");
    });
    Assert.equal(names.filter(name => name === _hintName).length, 3);
});

await test("the licenses load once for all tabs with the Settings page", async () => {
    const load = mock.fn(() => Promise.resolve("planted 1.0.0 (MIT)"));
    const tabs = new TabCommands();
    tabs.Add();
    tabs.OpenPage(1, "Settings");
    tabs.OpenPage(2, "Settings");
    [1, 2].forEach(id => {
        tabs.ChangeHistory(id, OpenCategory("Licenses"));
    });
    render(TestPageArea(tabs, EnglishTexts, NewServices({ Licenses: NewLicenses(load) })));

    for (const id of [1, 2]) {
        act(() => {
            tabs.Select(id);
        });
        const page = within(screen.getByRole("tabpanel"));
        await userEvent.click(page.getByText("Licenses", { selector: "summary" }));
        Assert.ok(await page.findByRole("textbox", { name: "Licenses" }));
    }

    Assert.equal(load.mock.callCount(), 1);
});