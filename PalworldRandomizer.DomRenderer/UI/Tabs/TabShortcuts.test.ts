import Assert from "node:assert/strict";
import { test, type TestContext } from "node:test";
import { TabCommands } from "./TabCommands.ts";
import { TabShortcuts } from "./TabShortcuts.ts";

/**
 * The number of the selected tab and the numbers of the closed ones after the chords, pressed one after the other in a
 * window with the tabs 1, 2 and 3, of which 2 is selected.
 */
function After(context: TestContext, isMac: boolean,
    ...chords: readonly string[]): readonly [number, readonly number[]] {
    context.mock.timers.enable({ apis: ["setTimeout"] });
    const tabs = new TabCommands();
    tabs.Add();
    tabs.Add();
    tabs.Select(2);
    const shortcuts = TabShortcuts(tabs, isMac);
    chords.forEach(chord => shortcuts.get(chord)?.());
    context.mock.timers.reset();
    const state = tabs.State.getState();
    return [state.SelectedId, state.ClosedIds];
}

/** Whether a chord is a shortcut of the tabs on a Mac or on another system. */
function IsShortcut(isMac: boolean): (chord: string) => boolean {
    const shortcuts = TabShortcuts(new TabCommands(), isMac);
    return chord => shortcuts.has(chord);
}

await test("Control keys add, close and bring back tabs", context => {
    Assert.deepEqual(After(context, false, "Control+KeyT"), [4, []]);
    Assert.deepEqual(After(context, false, "Control+KeyW"), [3, [2]]);
    Assert.deepEqual(After(context, false, "Control+KeyW", "Control+Shift+KeyT"), [2, []]);
});

await test("Control and a digit select the tab at that place", context => {
    Assert.deepEqual(After(context, false, "Control+Digit1"), [1, []]);
    Assert.deepEqual(After(context, false, "Control+Digit3"), [3, []]);
    Assert.deepEqual(After(context, false, "Control+Digit9"), [2, []]);
});

await test("Control+Tab and Control+Shift+Tab select the next and the previous tab on every system", context => {
    [false, true].forEach(isMac => {
        Assert.deepEqual(After(context, isMac, "Control+Tab"), [3, []]);
        Assert.deepEqual(After(context, isMac, "Control+Shift+Tab"), [1, []]);
    });
});

await test("Command keys add, close and bring back tabs on a Mac", context => {
    Assert.deepEqual(After(context, true, "Meta+KeyT"), [4, []]);
    Assert.deepEqual(After(context, true, "Meta+KeyW"), [3, [2]]);
    Assert.deepEqual(After(context, true, "Meta+KeyW", "Shift+Meta+KeyT"), [2, []]);
});

await test("Command and a digit select the tab at that place on a Mac", context => {
    Assert.deepEqual(After(context, true, "Meta+Digit1"), [1, []]);
    Assert.deepEqual(After(context, true, "Meta+Digit9"), [2, []]);
});

await test("Shift+Command and a bracket select the next and the previous tab on a Mac", context => {
    Assert.deepEqual(After(context, true, "Shift+Meta+BracketRight"), [3, []]);
    Assert.deepEqual(After(context, true, "Shift+Meta+BracketLeft"), [1, []]);
});

await test("the Control keys of the other systems do nothing on a Mac", () => {
    const macChords = TabShortcuts(new TabCommands(), true);
    const otherChords = [...TabShortcuts(new TabCommands(), false).keys()];
    Assert.deepEqual(otherChords.filter(chord => macChords.has(chord)), ["Control+Tab", "Control+Shift+Tab"]);
});

await test("the keys of back and forward keep their default while no page has a history", () => {
    Assert.deepEqual(["Meta+BracketLeft", "Meta+BracketRight"].filter(IsShortcut(true)), []);
    Assert.deepEqual(["Alt+ArrowLeft", "Alt+ArrowRight"].filter(IsShortcut(false)), []);
});

await test("the word moves of a Mac keep their default", () => {
    Assert.deepEqual(["Alt+ArrowLeft", "Alt+ArrowRight"].filter(IsShortcut(true)), []);
});