import Assert from "node:assert/strict";
import { afterEach, test } from "node:test";
import { act, cleanup, screen, within } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import EnglishTexts from "../../../PalworldRandomizer.Core/Metadata/Locales/en.yml";
import { AddAreaSizes, SmallPage } from "../Docking/TestAreaSize.ts";
import { OpenTitles } from "../History/TestHistoryList.ts";
import { NewLicenses } from "../Licenses/TestLicenses.ts";
import { AddPopovers } from "../PopUps/TestPopovers.ts";
import { HasFocus } from "../Shared/TestFocus.ts";
import { AddLayout } from "../Shared/TestLayout.ts";
import { BackTitles, CategoryButton, DrawPage, MarkedTitles, ScrollDown, Scroller } from "./TestCategories.tsx";
import { NewServices } from "./TestServices.ts";

/** The titles of the categories, with a star after the current one, and what the main part shows. */
function Shown(): readonly string[] {
    const contents = [".setup", ".licenses"].filter(selector => document.querySelector(selector) !== null);
    return [...MarkedTitles(), ...contents];
}

AddLayout();
AddPopovers();
afterEach(cleanup);

await test("the Settings page opens with Setup, and a click in the list shows the licenses in its place", async () => {
    DrawPage("Settings");
    Assert.deepEqual(Shown(), ["Setup*", "Licenses", ".setup"]);
    Assert.ok(within(screen.getByRole("region", { name: "Categories" })).getByRole("list"));
    await userEvent.click(CategoryButton("Licenses"));
    Assert.deepEqual(Shown(), ["Setup", "Licenses*", ".licenses"]);
});

await test("the keyboard alone opens a category, whose button keeps the focus", async () => {
    DrawPage("Settings");
    screen.getByRole("button", { name: "Hide Categories" }).focus();
    await userEvent.tab();
    Assert.ok(HasFocus(CategoryButton("Setup")));
    await userEvent.tab();
    await userEvent.keyboard("{Enter}");
    Assert.deepEqual(Shown(), ["Setup", "Licenses*", ".licenses"]);
    Assert.ok(HasFocus(CategoryButton("Licenses")));
});

await test("back and forward go through the opened categories of the tab", async () => {
    const { Tabs: tabs } = DrawPage("Settings");
    Assert.ok(screen.queryByRole("button", { name: "Back" }) === null);
    await userEvent.click(CategoryButton("Licenses"));
    await userEvent.click(CategoryButton("Licenses"));
    await userEvent.click(screen.getByRole("button", { name: "Back" }));
    Assert.deepEqual(Shown(), ["Setup*", "Licenses", ".setup"]);
    Assert.equal(screen.getByRole("button", { name: "Back" }).ariaDisabled, "true");
    await userEvent.click(screen.getByRole("button", { name: "Forward" }));
    Assert.deepEqual(Shown(), ["Setup", "Licenses*", ".licenses"]);
    act(() => {
        tabs.Add();
        tabs.OpenPage(2, "Settings");
    });
    Assert.deepEqual(Shown().slice(0, 2), ["Setup*", "Licenses"]);
    Assert.ok(screen.queryByRole("button", { name: "Back" }) === null);
});

await test("the list of the history names the categories in the language of the app, also after a change", async () => {
    const page = DrawPage("Settings");
    await userEvent.click(CategoryButton("Licenses"));
    await userEvent.click(CategoryButton("Setup"));
    Assert.deepEqual(await BackTitles(), ["Licenses", "Setup"]);
    page.DrawIn({ ...EnglishTexts, SetupCategoryName: "Einrichtung", LicensesCategoryName: "Lizenzen" });
    Assert.deepEqual(OpenTitles(), ["Lizenzen", "Einrichtung"]);
});

await test("a click on the category that shows leaves it at its place and adds no entry", async () => {
    DrawPage("Settings");
    ScrollDown(Scroller(), 40);
    await userEvent.click(CategoryButton("Setup"));
    Assert.equal(Scroller().scrollTop, 40);
    Assert.ok(screen.queryByRole("button", { name: "Back" }) === null);
});

await test("each tab keeps the places of its categories while another tab shows", async () => {
    const { Tabs: tabs } = DrawPage("Settings");
    ScrollDown(Scroller(), 40);
    await userEvent.click(CategoryButton("Licenses"));
    ScrollDown(Scroller(), 20);
    act(() => {
        tabs.Add();
        tabs.OpenPage(2, "Settings");
    });
    const other = screen.getByRole("group", { name: "the main part" });
    Assert.notEqual(other, Scroller());
    Assert.equal(other.scrollTop, 0);
    await userEvent.click(CategoryButton("Licenses"));
    Assert.equal(other.scrollTop, 0);
    act(() => {
        tabs.SelectAt(0);
    });
    Assert.equal(Scroller().scrollTop, 20);
    await userEvent.click(CategoryButton("Setup"));
    Assert.equal(Scroller().scrollTop, 40);
});

await test("the open licenses show their text at its place again, in their tab alone", async () => {
    const licenses = NewLicenses(() => Promise.resolve("planted 1.0.0 (MIT)"));
    const { Tabs: tabs } = DrawPage("Settings", NewServices({ Licenses: licenses }));
    await userEvent.click(CategoryButton("Licenses"));
    await userEvent.click(screen.getByText("Licenses", { selector: "summary" }));
    ScrollDown(await screen.findByRole("textbox", { name: "Licenses" }), 30);
    await userEvent.click(CategoryButton("Setup"));
    Assert.equal(document.querySelector(".licenses"), null);
    await userEvent.click(CategoryButton("Licenses"));
    Assert.equal(document.querySelector<HTMLDetailsElement>(".licenses")?.open, true);
    Assert.equal(screen.getByRole("textbox", { name: "Licenses" }).scrollTop, 30);
    act(() => {
        tabs.Add();
        tabs.OpenPage(2, "Settings");
    });
    await userEvent.click(CategoryButton("Licenses"));
    const page = within(screen.getByRole("tabpanel"));
    const other = page.getByText("Licenses", { selector: "summary" }).parentElement;
    Assert.ok(other instanceof HTMLDetailsElement);
    Assert.equal(other.open, false);
});

await test("the page takes the focus when the control that had it goes with its category", async () => {
    const { Tabs: tabs } = DrawPage("Settings");
    await userEvent.click(screen.getByRole("combobox", { name: "Language" }));
    act(() => {
        tabs.ChangeHistory(1, history => ({ ...history, Current: { Text: null, Category: "Licenses" } }));
    });
    Assert.ok(HasFocus(Scroller()));
});

await test("in a small page a category from the list comes out from under it, also the current one", async () => {
    const reportSize = AddAreaSizes();
    DrawPage("Settings");
    reportSize(...SmallPage);

    for (const [title, content] of [["Setup", ".setup"], ["Licenses", ".licenses"]] as const) {
        await userEvent.click(screen.getByRole("button", { name: "Categories" }));
        Assert.equal(getComputedStyle(Scroller()).visibility, "hidden");
        await userEvent.click(CategoryButton(title));
        Assert.equal(getComputedStyle(Scroller()).visibility, "visible");
        Assert.ok(Scroller().querySelector(content));
        Assert.ok(HasFocus(screen.getByRole("button", { name: "Categories" })));
    }

    AddLayout();
});