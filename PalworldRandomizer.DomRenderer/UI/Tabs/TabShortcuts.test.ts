import Assert from "node:assert/strict";
import { test, type TestContext } from "node:test";
import { TabCommands } from "./TabCommands.ts";
import { TabShortcuts } from "./TabShortcuts.ts";
import { NewThreeTabs } from "./TestTabs.ts";

/**
 * The number of the selected tab and the numbers of the closed ones after the chords, pressed one after the other in a
 * window with the tabs 1, 2 and 3, of which 2 is selected.
 */
function After(context: TestContext, isMac: boolean,
    ...chords: readonly string[]): readonly [number, readonly number[]] {
    context.mock.timers.enable({ apis: ["setTimeout"] });
    const tabs = NewThreeTabs();
    tabs.Select(2);
    const shortcuts = TabShortcuts(tabs, isMac, false);
    chords.forEach(chord => {
        shortcuts.get(chord)?.();
    });
    context.mock.timers.reset();
    const state = tabs.State.getState();
    return [state.SelectedId, state.ClosedIds];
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

await test("the app leaves Shift+Command and a bracket to Firefox on a Mac, and no other key", () => {
    const leftToFirefox = [true, false].map(isMac => {
        const inFirefox = TabShortcuts(new TabCommands(), isMac, true);
        return [...TabShortcuts(new TabCommands(), isMac, false).keys()].filter(chord => !inFirefox.has(chord));
    });
    Assert.deepEqual(leftToFirefox, [["Shift+Meta+BracketRight", "Shift+Meta+BracketLeft"], []]);
});

await test("the Control keys of the other systems do nothing on a Mac", () => {
    const macChords = TabShortcuts(new TabCommands(), true, false);
    const otherChords = [...TabShortcuts(new TabCommands(), false, false).keys()];
    Assert.deepEqual(otherChords.filter(chord => macChords.has(chord)), ["Control+Tab", "Control+Shift+Tab"]);
});

await test("the keys of a Mac do nothing with the Windows or Super key of the other systems", context => {
    ["Meta+KeyT", "Meta+KeyW", "Shift+Meta+KeyT", "Meta+Digit1", "Shift+Meta+BracketLeft", "Shift+Meta+BracketRight"]
        .forEach(chord => {
            Assert.deepEqual(After(context, false, "Control+KeyW", chord), [3, [2]], chord);
        });
});