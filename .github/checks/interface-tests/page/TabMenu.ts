import { Count, MenuRow, PageButton, Plus, Strip, Tab } from "./Looks.ts";
import type { TestApp } from "./TestApp.ts";

/** Picks the row in the menu of the tab, by the name of its text without the word RowName. */
export async function Pick(app: TestApp, id: number, row: string): Promise<void> {
    await app.OpenMenu(Tab(id));
    await app.Click(MenuRow(`${row}RowName`));
}

/** Opens a page in the first of two tabs, docks it at the left and takes the second one in use. */
export async function DockFirst(app: TestApp, page: string): Promise<void> {
    await app.Step(`${page} docks at the left`, async () => {
        await app.Click(PageButton(page));
        await app.Click(Plus);
        await Pick(app, 1, "DockTabLeft");
    }, [Strip, "1< 2*"], [Count(".page-place"), 2]);
}