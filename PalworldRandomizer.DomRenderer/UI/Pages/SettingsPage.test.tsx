import Assert from "node:assert/strict";
import { afterEach, test } from "node:test";
import { act, cleanup, render, screen, within } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import type { ReactNode } from "react";
import EnglishTexts from "../../../PalworldRandomizer.Core/Metadata/Locales/en.yml";
import { AddAreaSizes } from "../Docking/TestAreaSize.ts";
import { HistoryButtons } from "../History/HistoryButtons.tsx";
import { AddPopovers } from "../PopUps/TestPopovers.ts";
import { AddLayout } from "../Shared/TestLayout.ts";
import { TabCommands } from "../Tabs/TabCommands.ts";
import type { Texts } from "../Texts/Texts.ts";
import type { AppPage } from "./AppPage.ts";
import { PageArea } from "./PageArea.tsx";
import { NewServices } from "./TestServices.ts";

/** The page area with the tabs under the history buttons. */
function DrawnPages(tabs: TabCommands, texts: Texts): ReactNode {
    return <>
        <HistoryButtons Tabs={tabs} Texts={texts} />
        <PageArea Tabs={tabs} Services={NewServices()} Texts={texts} ErrorLog={{ ReportError: Assert.fail }} />
    </>;
}

/** Draws a window with one tab, which shows the page, and returns its tabs and what draws it in other texts. */
function DrawPage(page: AppPage) {
    const tabs = new TabCommands();
    tabs.OpenPage(1, page);
    const { rerender } = render(DrawnPages(tabs, EnglishTexts));
    return {
        Tabs: tabs,

        /** Draws the window again in the texts. */
        DrawIn(texts: Texts): void {
            rerender(DrawnPages(tabs, texts));
        },
    };
}

/** The buttons of the list of the categories. */
function CategoryButtons(): readonly HTMLElement[] {
    return within(screen.getByRole("list")).getAllByRole("button");
}

/** The button of the category with the title. */
function CategoryButton(title: string): HTMLElement {
    return within(screen.getByRole("list")).getByRole("button", { name: title });
}

/** The titles of the categories, with a star after the current one, and what the main part shows. */
function Shown(): readonly string[] {
    const titles = CategoryButtons()
        .map(button => `${button.textContent}${button.getAttribute("aria-current") === "true" ? "*" : ""}`);
    const contents = [".setup", ".licenses"].filter(selector => document.querySelector(selector) !== null);
    return [...titles, ...contents];
}

/** The element that scrolls the main part of the page. */
function Scroller(): Element {
    const [part] = document.getElementsByClassName("docked-part");
    Assert.ok(part);
    return part;
}

/** Clicks the right mouse button on the back button, and returns the titles in its list. */
async function BackTitles(): Promise<readonly (string | null)[]> {
    await userEvent.pointer({ keys: "[MouseRight]", target: screen.getByRole("button", { name: "Back" }) });
    return OpenTitles();
}

/** The titles in the open list of the history. */
function OpenTitles(): readonly (string | null)[] {
    return screen.getAllByRole("menuitem").map(row => row.textContent);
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

await test("the panel of Randomizer Settings holds no list", () => {
    DrawPage("RandomizerSettings");
    Assert.ok(screen.getByRole("region", { name: "Categories" }));
    Assert.ok(screen.queryByRole("list") === null);
});

await test("the keyboard alone opens a category, whose button keeps the focus", async () => {
    DrawPage("Settings");
    screen.getByRole("button", { name: "Hide Categories" }).focus();
    await userEvent.tab();
    Assert.ok(document.activeElement === CategoryButton("Setup"));
    await userEvent.tab();
    await userEvent.keyboard("{Enter}");
    Assert.deepEqual(Shown(), ["Setup", "Licenses*", ".licenses"]);
    Assert.ok(document.activeElement === CategoryButton("Licenses"));
});

await test("back and forward go through the opened categories of the tab", async () => {
    const { Tabs: tabs } = DrawPage("Settings");
    Assert.ok(screen.queryByRole("button", { name: "Back" }) === null);
    await userEvent.click(CategoryButton("Licenses"));
    await userEvent.click(CategoryButton("Licenses"));
    await userEvent.click(screen.getByRole("button", { name: "Back" }));
    Assert.deepEqual(Shown(), ["Setup*", "Licenses", ".setup"]);
    Assert.equal(screen.getByRole<HTMLButtonElement>("button", { name: "Back" }).disabled, true);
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

await test("a category from the list shows from its top, also the current one, and a tab keeps its place", async () => {
    const { Tabs: tabs } = DrawPage("Settings");

    for (const title of ["Licenses", "Licenses", "Setup"]) {
        Scroller().scrollTop = 40;
        await userEvent.click(CategoryButton(title));
        Assert.equal(Scroller().scrollTop, 0);
    }

    Scroller().scrollTop = 40;
    act(() => {
        tabs.Add();
    });
    act(() => {
        tabs.SelectAt(0);
    });
    Assert.equal(Scroller().scrollTop, 40);
});

await test("the page takes the focus when the control that had it goes with its category", async () => {
    const { Tabs: tabs } = DrawPage("Settings");
    await userEvent.click(screen.getByRole("combobox", { name: "Language" }));
    act(() => {
        tabs.ChangeHistory(1, history => ({ ...history, Current: { Text: null, Category: "Licenses" } }));
    });
    Assert.ok(document.activeElement === screen.getByRole("tabpanel"));
});

await test("in a small page a category from the list comes out from under it, also the current one", async () => {
    const reportSize = AddAreaSizes();
    DrawPage("Settings");
    act(() => {
        reportSize(30, 50);
    });

    for (const [title, content] of [["Setup", ".setup"], ["Licenses", ".licenses"]] as const) {
        await userEvent.click(screen.getByRole("button", { name: "Categories" }));
        Assert.equal(getComputedStyle(Scroller()).visibility, "hidden");
        await userEvent.click(CategoryButton(title));
        Assert.equal(getComputedStyle(Scroller()).visibility, "visible");
        Assert.ok(Scroller().querySelector(content));
        Assert.ok(document.activeElement === screen.getByRole("button", { name: "Categories" }));
    }

    AddLayout();
});