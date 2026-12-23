import Assert from "node:assert/strict";
import { afterEach, test } from "node:test";
import { act, cleanup, render, screen } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import EnglishTexts from "../../../PalworldRandomizer.Core/Metadata/Locales/en.yml";
import { SelectedTab } from "../Tabs/SelectedTab.ts";
import { TabCommands } from "../Tabs/TabCommands.ts";
import { HistoryButtons } from "./HistoryButtons.tsx";
import { Visit } from "./HistoryRules.ts";

/** Draws the buttons of a window with one tab, whose page then visits an entry with each of the texts. */
function DrawButtons(...visited: readonly string[]): TabCommands {
    const tabs = new TabCommands();
    render(<HistoryButtons Tabs={tabs} Texts={EnglishTexts} />);
    act(() => {
        visited.forEach(text => {
            tabs.ChangeHistory(1, history => Visit(history, { Text: text }));
        });
    });
    return tabs;
}

/** The text of the current entry of the page of the selected tab. */
function CurrentText(tabs: TabCommands): string | null {
    return SelectedTab(tabs.State.getState()).Page.History.Current.Text;
}

/** The name of each button that shows, with whether it is enabled. */
function ButtonStates(): readonly (readonly [string | null, boolean])[] {
    return screen.queryAllByRole<HTMLButtonElement>("button")
        .map(button => [button.getAttribute("aria-label"), !button.disabled]);
}

/** Clicks the button of the name. */
async function Click(name: string): Promise<void> {
    await userEvent.click(screen.getByRole("button", { name }));
}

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