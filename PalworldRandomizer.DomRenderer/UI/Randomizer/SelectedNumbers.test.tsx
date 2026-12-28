import Assert from "node:assert/strict";
import { afterEach, test } from "node:test";
import { cleanup } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import { HasFocus } from "../Shared/TestFocus.ts";
import { MouseOn, SelectedText } from "../Shared/TestNumberBox.ts";
import type { RandomizerCategory } from "./RandomizerCategory.ts";
import { Box, DrawCategory, GroupMaximum, GroupMinimum } from "./TestCategory.tsx";

/** Numbers whose labels are the name of the row and a caption in it, each with its category. */
const _labeled: readonly (readonly [RandomizerCategory, string])[] = [
    ["IndividualCountMultiplier", "Overworld (%)"], ["SpawnGroupSettings", GroupMaximum],
];

/** The label that the page shows for the box. */
function LabelOf(name: string): HTMLLabelElement {
    const label = Box(name).labels?.[0];
    Assert.ok(label, name);
    return label;
}

/** The selected text in the box, which has to have the focus. */
function SelectedIn(name: string): string {
    const box = Box(name);
    Assert.ok(HasFocus(box), name);
    return SelectedText(box);
}

afterEach(cleanup);

await test("a click on one end of a range selects its number, also when it ends an entry that changes it", async () => {
    DrawCategory("SpawnGroupSettings");
    const user = userEvent.setup();
    await user.click(Box(GroupMinimum));
    await user.keyboard("5");
    await user.click(Box(GroupMaximum));
    Assert.deepEqual([Box(GroupMaximum).value, SelectedIn(GroupMaximum)], ["5", "5"]);
    await user.keyboard("8{Enter}");
    Assert.deepEqual([Box(GroupMinimum).value, Box(GroupMaximum).value], ["5", "8"]);
});

await test("a click on the name of a row or on a caption selects its number", async () => {
    for (const [category, name] of _labeled) {
        DrawCategory(category);
        const user = userEvent.setup();
        await user.click(LabelOf(name));
        Assert.equal(SelectedIn(name), Box(name).value, name);
        await user.keyboard("9{Enter}");
        Assert.equal(Box(name).value, "9", name);
        cleanup();
    }
});

await test("a number typed right after the drag of a weight replaces the weight", async () => {
    const [first, second] = [1, 2].map(rarity => `Weight Of Each Rarity: Rarity ${String(rarity)}`);
    Assert.ok(first !== undefined && second !== undefined);
    DrawCategory("Probability");
    const user = userEvent.setup();
    await user.pointer([{ keys: "[MouseLeft>]", ...MouseOn(Box(first), 0) }, MouseOn(Box(first), 40)]);
    Assert.equal(SelectedIn(first), "");
    await user.pointer("[/MouseLeft]");
    Assert.equal(SelectedIn(first), "68");
    await user.keyboard("75");
    await user.click(Box(second));
    Assert.deepEqual([Box(first).value, SelectedIn(second)], ["75", "60"]);
});