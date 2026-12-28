import Assert from "node:assert/strict";
import { afterEach, test } from "node:test";
import { cleanup, render, screen } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import EnglishTexts from "../../../PalworldRandomizer.Core/Metadata/Locales/en.yml";
import { RandomizerSettingsPage } from "../Pages/RandomizerSettingsPage.tsx";
import type { PointerPlace } from "../Shared/PointerPlace.ts";
import type { RandomizerCategory } from "./RandomizerCategory.ts";
import { NewRandomizer } from "./TestRandomizerStore.ts";

/** The lower end of a range of 1 to 3. */
const _minimum = "Randomized Group Size: Minimum";

/** The upper end of the range. */
const _maximum = "Randomized Group Size: Maximum";

/** Numbers whose labels are the name of the row and a caption in it, each with its category. */
const _labeled: readonly (readonly [RandomizerCategory, string])[] = [
    ["IndividualCountMultiplier", "Overworld (%)"], ["SpawnGroupSettings", _maximum],
];

/** Draws the category with the default values. */
function DrawCategory(category: RandomizerCategory): void {
    render(<RandomizerSettingsPage Category={category} Randomizer={NewRandomizer()} Texts={EnglishTexts} />);
}

/** The number box with the accessible name. */
function Box(name: string): HTMLInputElement {
    return screen.getByLabelText<HTMLInputElement>(name);
}

/** The label that the page shows for the box. */
function LabelOf(name: string): HTMLLabelElement {
    const label = Box(name).labels?.[0];
    Assert.ok(label, name);
    return label;
}

/** The selected text in the box, which has to have the focus. */
function SelectedIn(name: string): string {
    const box = Box(name);
    Assert.equal(document.activeElement === box, true, name);
    return box.value.slice(box.selectionStart ?? 0, box.selectionEnd ?? 0);
}

/** The mouse on the box at the distance across from where the test presses. */
function At(name: string, distance: number): PointerPlace {
    return { target: Box(name), coords: { clientX: 100 + distance, clientY: 10 } };
}

afterEach(cleanup);

await test("a click on one end of a range selects its number, also when it ends an entry that changes it", async () => {
    DrawCategory("SpawnGroupSettings");
    const user = userEvent.setup();
    await user.click(Box(_minimum));
    await user.keyboard("5");
    await user.click(Box(_maximum));
    Assert.deepEqual([Box(_maximum).value, SelectedIn(_maximum)], ["5", "5"]);
    await user.keyboard("8{Enter}");
    Assert.deepEqual([Box(_minimum).value, Box(_maximum).value], ["5", "8"]);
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
    await user.pointer([{ keys: "[MouseLeft>]", ...At(first, 0) }, At(first, 40)]);
    Assert.equal(SelectedIn(first), "");
    await user.pointer("[/MouseLeft]");
    Assert.equal(SelectedIn(first), "68");
    await user.keyboard("75");
    await user.click(Box(second));
    Assert.deepEqual([Box(first).value, SelectedIn(second)], ["75", "60"]);
});