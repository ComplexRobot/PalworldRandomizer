import Assert from "node:assert/strict";
import { test } from "node:test";
import { SelectedTab } from "../Tabs/SelectedTab.ts";
import { TabCommands } from "../Tabs/TabCommands.ts";
import { GoBack, Visit } from "./HistoryRules.ts";
import { HistoryShortcuts } from "./HistoryShortcuts.ts";

/** The tabs of a window with one tab, whose page stands on the second of three entries. */
function OnSecondOfThree(): TabCommands {
    const tabs = new TabCommands();
    ["Second", "Third"].forEach(text => {
        tabs.ChangeHistory(1, history => Visit(history, { Text: text }));
    });
    tabs.ChangeHistory(1, GoBack);
    return tabs;
}

/** The text of the current entry after the chord, pressed on the second of three entries. */
function After(isMac: boolean, chord: string): string | null {
    const tabs = OnSecondOfThree();
    HistoryShortcuts(tabs, isMac).get(chord)?.();
    return SelectedTab(tabs.State.getState()).Page.History.Current.Text;
}

/** The chords that act on a Mac or on another system. */
function ChordsOf(tabs: TabCommands, isMac: boolean): readonly string[] {
    return [...HistoryShortcuts(tabs, isMac).keys()];
}

await test("Alt and an arrow, the Back and Forward keys and the side buttons go back and forward", () => {
    ["Alt+ArrowLeft", "BrowserBack", "MouseBack"].forEach(chord => {
        Assert.equal(After(false, chord), null, chord);
    });
    ["Alt+ArrowRight", "BrowserForward", "MouseForward"].forEach(chord => {
        Assert.equal(After(false, chord), "Third", chord);
    });
});

await test("Command and a bracket, the Back and Forward keys and the side buttons go back and forward on a Mac", () => {
    ["Meta+BracketLeft", "BrowserBack", "MouseBack"].forEach(chord => {
        Assert.equal(After(true, chord), null, chord);
    });
    ["Meta+BracketRight", "BrowserForward", "MouseForward"].forEach(chord => {
        Assert.equal(After(true, chord), "Third", chord);
    });
});

await test("the keys of back and forward keep their default while the history leads nowhere", () => {
    const tabs = new TabCommands();
    Assert.deepEqual([false, true].flatMap(isMac => ChordsOf(tabs, isMac)), []);
});

await test("only the way that leads to an entry has shortcuts", () => {
    const tabs = OnSecondOfThree();
    tabs.ChangeHistory(1, GoBack);
    Assert.deepEqual(ChordsOf(tabs, false), ["Alt+ArrowRight", "BrowserForward", "MouseForward"]);
});

await test("the word moves of a Mac keep their default", () => {
    const chords = ChordsOf(OnSecondOfThree(), true);
    Assert.deepEqual(["Alt+ArrowLeft", "Alt+ArrowRight"].filter(chord => chords.includes(chord)), []);
});

await test("the shortcuts move in the history of the selected tab alone", () => {
    const tabs = OnSecondOfThree();
    tabs.Add();
    Assert.deepEqual(ChordsOf(tabs, false), []);
    tabs.ChangeHistory(2, history => Visit(history, { Text: "Other" }));
    HistoryShortcuts(tabs, false).get("MouseBack")?.();
    Assert.deepEqual(tabs.State.getState().Tabs.map(tab => tab.Page.History.Current.Text), ["Second", null]);
});