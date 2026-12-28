import Assert from "node:assert/strict";
import { afterEach, test } from "node:test";
import { act, cleanup, render, screen } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import type { Arrangement } from "../Docking/Arrangement.ts";
import { AddAreaSizes } from "../Docking/TestAreaSize.ts";
import { AddLayout } from "../Shared/TestLayout.ts";
import { TabCommands } from "../Tabs/TabCommands.ts";
import type { PageName } from "./PageName.ts";
import { TestPageArea } from "./TestPageArea.tsx";

/** The title of the panel of the Spawn Editor. */
const _spawnAreas = "Spawn areas";

/** The title of the panel of both pages with settings. */
const _categories = "Categories";

/** Draws the page area of a window with one tab for each of the pages, of which the last one is selected. */
function DrawPages(...pages: readonly PageName[]): TabCommands {
    const tabs = new TabCommands();
    pages.forEach((page, place) => {
        if (place > 0) {
            tabs.Add();
        }

        tabs.OpenPage(place + 1, page);
    });
    render(TestPageArea(tabs));
    return tabs;
}

/** The titles of the open panels of the page that shows. */
function Panels(): readonly (string | undefined)[] {
    return screen.queryAllByRole("region").filter(region => region.classList.contains("docked-panel"))
        .map(panel => panel.querySelector("h2")?.textContent);
}

/** Shows the tab at the place, counted from 0. */
function Select(tabs: TabCommands, place: number): void {
    act(() => {
        tabs.SelectAt(place);
    });
}

/** The arrangement of the page in the tab at the place, counted from 0. */
function ArrangementAt(tabs: TabCommands, place: number): Arrangement {
    const tab = tabs.State.getState().Tabs[place];
    Assert.ok(tab);
    return tab.Page.Arrangement;
}

/** The border of the panel of the Spawn Editor that shows. */
function Border(): HTMLElement {
    return screen.getByRole("separator", { name: _spawnAreas });
}

/** Presses the keys on the border of the page that shows. */
async function PressOnBorder(keys: string): Promise<void> {
    Border().focus();
    await userEvent.keyboard(keys);
}

/**
 * Draws two tabs with the Spawn Editor in an area of 100 by 100 rem. The second one shows, with its border at the start
 * of its way. The user moved the border of the first one last, to the end of its way.
 */
async function DrawEditors(): Promise<TabCommands> {
    const reportSize = AddAreaSizes();
    const tabs = DrawPages("SpawnEditor", "SpawnEditor");

    /** Shows the tab at the place. A page learns its size only while it is on the screen. */
    function Show(place: number): void {
        Select(tabs, place);
        reportSize(100, 100);
    }

    Show(1);
    await PressOnBorder("{Home}");
    Show(0);
    await PressOnBorder("{End}");
    Show(1);
    Assert.notDeepEqual(ArrangementAt(tabs, 0), ArrangementAt(tabs, 1));
    return tabs;
}

/** Opens the Spawn Editor in a new tab, which gets the number. */
function OpenEditor(tabs: TabCommands, id: number): void {
    act(() => {
        tabs.Add();
        tabs.OpenPage(id, "SpawnEditor");
    });
}

/** Opens the Spawn Editor in a third tab and returns the arrangement that it has there. */
function OpenedArrangement(tabs: TabCommands): Arrangement {
    OpenEditor(tabs, 3);
    return ArrangementAt(tabs, 2);
}

/** Drags the border of the page that shows to the right, and leaves the button down. */
async function DragBorder(user: ReturnType<typeof userEvent.setup>): Promise<void> {
    const target = Border();
    await user.pointer([
        { keys: "[MouseLeft>]", target, coords: { clientX: 300, clientY: 10 } },
        { target, coords: { clientX: 500, clientY: 10 } },
    ]);
}

AddLayout();
afterEach(cleanup);

await test("each page has its panels, and the New Tab page has none", () => {
    const tabs = DrawPages("Settings", "RandomizerSettings", "RandomizerGenerate", "SpawnEditor", "NewTab");
    const panels = [0, 1, 2, 3, 4].map(place => {
        Select(tabs, place);
        return Panels();
    });
    Assert.deepEqual(panels,
        [[_categories], [_categories], ["Generation status", "Results"], [_spawnAreas], []]);
});

await test("a panel hides in its tab alone, and the page then opens like this in a new tab", async () => {
    const tabs = DrawPages("SpawnEditor", "Settings", "SpawnEditor");
    await userEvent.click(screen.getByRole("button", { name: `Hide ${_spawnAreas}` }));
    Assert.deepEqual(Panels(), []);
    Select(tabs, 0);
    Assert.deepEqual(Panels(), [_spawnAreas]);
    Select(tabs, 1);
    Assert.deepEqual(Panels(), [_categories]);
    OpenEditor(tabs, 4);
    Assert.deepEqual(Panels(), []);
    Assert.ok(screen.getByRole("button", { name: _spawnAreas }));
});

await test("a key on a border at the end of its way does not count as the last change of the page", async () => {
    const tabs = await DrawEditors();
    await PressOnBorder("{Home}{ArrowLeft}");
    Assert.deepEqual(OpenedArrangement(tabs), ArrangementAt(tabs, 0));
});

await test("the drag of a border that Escape ends does not count as the last change of the page", async () => {
    const tabs = await DrawEditors();
    const before = ArrangementAt(tabs, 1);
    const user = userEvent.setup();
    await DragBorder(user);
    Assert.notDeepEqual(ArrangementAt(tabs, 1), before);
    await user.keyboard("{Escape}");
    await user.pointer("[/MouseLeft]");
    Assert.deepEqual(ArrangementAt(tabs, 1), before);
    Assert.deepEqual(OpenedArrangement(tabs), ArrangementAt(tabs, 0));
});

await test("a page opens with the border where the last drag left it", async () => {
    const tabs = await DrawEditors();
    const before = ArrangementAt(tabs, 1);
    const user = userEvent.setup();
    await DragBorder(user);
    await user.pointer("[/MouseLeft]");
    const moved = ArrangementAt(tabs, 1);
    Assert.notDeepEqual(moved, before);
    Assert.deepEqual(OpenedArrangement(tabs), moved);
});