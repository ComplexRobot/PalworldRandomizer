import Assert from "node:assert/strict";
import { render, screen, within } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import type { ReactNode } from "react";
import EnglishTexts from "../../../PalworldRandomizer.Core/Metadata/Locales/en.yml";
import { HistoryButtons } from "../History/HistoryButtons.tsx";
import { TabCommands } from "../Tabs/TabCommands.ts";
import type { Texts } from "../Texts/Texts.ts";
import type { AppPage } from "./AppPage.ts";
import type { IPageServices } from "./IPageServices.ts";
import { TestPageArea } from "./TestPageArea.tsx";
import { NewServices } from "./TestServices.ts";

/** The page area with the tabs under the history buttons. */
function DrawnPages(tabs: TabCommands, texts: Texts, services: IPageServices): ReactNode {
    return <>
        <HistoryButtons Tabs={tabs} Texts={texts} />
        {TestPageArea(tabs, texts, services)}
    </>;
}

/** The list of the categories in the tab that shows. */
function List(): HTMLElement {
    const list = screen.getAllByRole("list").find(shown => shown.matches(".category-list"));
    Assert.ok(list);
    return list;
}

/** Draws a window with one tab, which shows the page, and returns its tabs and what draws it in other texts. */
export function DrawPage(page: AppPage, services = NewServices()) {
    const tabs = new TabCommands();
    tabs.OpenPage(1, page);
    const { rerender } = render(DrawnPages(tabs, EnglishTexts, services));
    return {
        Tabs: tabs,

        /** Draws the window again in the texts. */
        DrawIn(texts: Texts): void {
            rerender(DrawnPages(tabs, texts, services));
        },
    };
}

/** The button of the category with the title. */
export function CategoryButton(title: string): HTMLElement {
    return within(List()).getByRole("button", { name: title });
}

/** The titles in the list of the categories, with a star after the current one. */
export function MarkedTitles(): readonly string[] {
    return within(List()).getAllByRole("button")
        .map(button => `${button.textContent}${button.getAttribute("aria-current") === "true" ? "*" : ""}`);
}

/** The element that scrolls the main part of the page. */
export function Scroller(): HTMLElement {
    const part = document.querySelector<HTMLElement>(".docked-part");
    Assert.ok(part);
    return part;
}

/** Clicks the right mouse button on the back button, and returns the titles in its list. */
export async function BackTitles(): Promise<readonly (string | null)[]> {
    await userEvent.pointer({ keys: "[MouseRight]", target: screen.getByRole("button", { name: "Back" }) });
    return OpenTitles();
}

/** The titles in the open list of the history. */
export function OpenTitles(): readonly (string | null)[] {
    return screen.getAllByRole("menuitem").map(row => row.textContent);
}