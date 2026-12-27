import Assert from "node:assert/strict";
import { afterEach, test } from "node:test";
import { act, cleanup, render, screen, within } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import EnglishTexts from "../../../PalworldRandomizer.Core/Metadata/Locales/en.yml";
import { AddPopovers } from "../PopUps/TestPopovers.ts";
import { HasFocus } from "../Shared/TestFocus.ts";
import { SelectedTab } from "../Tabs/SelectedTab.ts";
import { TabCommands } from "../Tabs/TabCommands.ts";
import { NotedTexts } from "../Texts/TestTexts.ts";
import { HistoryButtons } from "./HistoryButtons.tsx";
import { GoBack, Visit } from "./HistoryRules.ts";
import { CurrentText, VisitEach } from "./TestHistory.ts";

/** Draws the buttons of a window with one tab, whose page then visits an entry with each of the texts. */
function DrawButtons(...visited: readonly string[]): TabCommands {
    const tabs = new TabCommands();
    render(<HistoryButtons Tabs={tabs} Texts={EnglishTexts} />);
    act(() => {
        VisitEach(tabs, visited);
    });
    return tabs;
}

/** The name of each button that shows, with whether it is enabled. */
function ButtonStates(): readonly (readonly [string | null, boolean])[] {
    return screen.queryAllByRole<HTMLButtonElement>("button")
        .map(button => [button.getAttribute("aria-label"), button.ariaDisabled === "false"]);
}

/** Clicks the button of the name. */
async function Click(name: string): Promise<void> {
    await userEvent.click(screen.getByRole("button", { name }));
}

/** Clicks the right mouse button on the button of the name. */
async function RightClick(name: string): Promise<void> {
    await userEvent.pointer({ keys: "[MouseRight]", target: screen.getByRole("button", { name }) });
}

/** Goes back one entry in the page of the first tab, as a shortcut does while a list is open. */
function StepBack(tabs: TabCommands): void {
    act(() => {
        tabs.ChangeHistory(1, GoBack);
    });
}

/** The rows of the open list, or none while no list is open. */
function OpenRows(): readonly HTMLElement[] {
    return screen.queryAllByRole("menu").flatMap(list => within(list).getAllByRole("menuitem"));
}

/** The titles of the rows of the open list. */
function OpenTitles(): readonly (string | null)[] {
    return OpenRows().map(row => row.textContent);
}

AddPopovers();
afterEach(cleanup);

await test("neither button shows while the history holds one entry", () => {
    DrawButtons();
    Assert.deepEqual(ButtonStates(), []);
});

await test("both buttons show with a second entry, and only back is enabled", () => {
    DrawButtons("Second");
    Assert.deepEqual(ButtonStates(), [["Back", true], ["Forward", false]]);
});

await test("a click on back and then on forward moves the current entry", async () => {
    const tabs = DrawButtons("Second");
    await Click("Back");
    Assert.equal(CurrentText(tabs), null);
    Assert.deepEqual(ButtonStates(), [["Back", false], ["Forward", true]]);
    await Click("Forward");
    Assert.equal(CurrentText(tabs), "Second");
    Assert.deepEqual(ButtonStates(), [["Back", true], ["Forward", false]]);
});

await test("a button that reached the end of the history keeps the focus and does nothing more", async () => {
    const tabs = DrawButtons("Second");

    for (const [name, text] of [["Back", null], ["Forward", "Second"]] as const) {
        const button = screen.getByRole<HTMLButtonElement>("button", { name });
        await Click(name);
        Assert.ok(document.activeElement === button);
        Assert.equal(button.disabled, false);
        await userEvent.keyboard("{Enter}");
        Assert.equal(CurrentText(tabs), text);
    }
});

await test("each tab has a history of its own", async () => {
    const tabs = DrawButtons("Second", "Third");
    act(() => {
        tabs.Add();
    });
    Assert.deepEqual(ButtonStates(), []);
    act(() => {
        tabs.ChangeHistory(2, history => Visit(history, { Text: "Other" }));
    });
    await Click("Back");
    act(() => {
        tabs.Select(1);
    });
    Assert.equal(CurrentText(tabs), "Third");
    Assert.deepEqual(ButtonStates(), [["Back", true], ["Forward", false]]);
});

await test("a right-click on back lists the entries behind, nearest first, and a click on one goes there", async () => {
    const tabs = DrawButtons("Second", "Third");
    await RightClick("Back");
    Assert.equal(screen.getByRole("menu").getAttribute("aria-label"), "Back");
    Assert.deepEqual(OpenTitles(), ["Second", "New Tab"]);
    Assert.equal(CurrentText(tabs), "Third");
    await userEvent.click(screen.getByText("New Tab"));
    Assert.deepEqual(OpenTitles(), []);
    Assert.equal(CurrentText(tabs), null);
    Assert.deepEqual(ButtonStates(), [["Back", false], ["Forward", true]]);
});

await test("a right-click on forward does the same with the entries ahead", async () => {
    const tabs = DrawButtons("Second", "Third");
    StepBack(tabs);
    StepBack(tabs);
    await RightClick("Forward");
    Assert.equal(screen.getByRole("menu").getAttribute("aria-label"), "Forward");
    Assert.deepEqual(OpenTitles(), ["Second", "Third"]);
    await userEvent.click(screen.getByText("Third"));
    Assert.deepEqual(OpenTitles(), []);
    Assert.equal(CurrentText(tabs), "Third");
});

await test("of two entries with the same text, the chosen one is current", async () => {
    const tabs = DrawButtons("Same", "Same", "Last");
    await RightClick("Back");
    Assert.deepEqual(OpenTitles(), ["Same", "Same", "New Tab"]);
    await userEvent.keyboard("{ArrowDown}{Enter}");
    const { Behind: behind, Ahead: ahead } = SelectedTab(tabs.State.getState()).Page.History;
    Assert.deepEqual([behind.length, ahead.length], [1, 2]);
});

await test("the list of back opens with the focus on its first row, and Down moves it to the next", async () => {
    DrawButtons("Second", "Third");
    await RightClick("Back");
    Assert.ok(HasFocus(OpenRows()[0]));
    await userEvent.keyboard("{ArrowDown}");
    Assert.ok(HasFocus(OpenRows()[1]));
});

await test("the first entry goes by the title of its page in the chosen language", async () => {
    const tabs = new TabCommands();
    const { rerender } = render(<HistoryButtons Tabs={tabs} Texts={EnglishTexts} />);
    act(() => {
        tabs.OpenPage(1, "SpawnEditor");
        VisitEach(tabs, ["Second"]);
    });
    await RightClick("Back");
    Assert.deepEqual(OpenTitles(), ["Pal Spawn Editor"]);
    rerender(<HistoryButtons Tabs={tabs} Texts={{ ...EnglishTexts, SpawnEditorPageName: "Pal-Spawn-Editor" }} />);
    Assert.deepEqual(OpenTitles(), ["Pal-Spawn-Editor"]);
});

await test("an open list follows the history and closes when no entry is left in it", async () => {
    const tabs = DrawButtons("Second", "Third");
    await RightClick("Back");
    StepBack(tabs);
    Assert.deepEqual(OpenTitles(), ["New Tab"]);
    StepBack(tabs);
    Assert.ok(screen.queryByRole("menu") === null);
    await RightClick("Forward");
    Assert.deepEqual(OpenTitles(), ["Second", "Third"]);
});

await test("a letter in a search box does not draw the buttons again", () => {
    const names: (string | symbol)[] = [];
    const tabs = new TabCommands();
    VisitEach(tabs, ["Second"]);
    render(<HistoryButtons Tabs={tabs} Texts={NotedTexts(names)} />);
    const drawn = names.length;
    Assert.ok(drawn > 0);
    act(() => {
        tabs.SearchIn(1, "p");
    });
    Assert.equal(names.length, drawn);
});