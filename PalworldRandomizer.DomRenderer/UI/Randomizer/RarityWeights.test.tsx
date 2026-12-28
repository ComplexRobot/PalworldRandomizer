import Assert from "node:assert/strict";
import { afterEach, mock, test } from "node:test";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import { type ReactNode, useState } from "react";
import EnglishTexts from "../../../PalworldRandomizer.Core/Metadata/Locales/en.yml";
import { TypeAtOnce } from "../GameFiles/TypeAtOnce.ts";
import type { PointerPlace } from "../Shared/PointerPlace.ts";
import { RarityWeights } from "./RarityWeights.tsx";
import { DefaultWeights, TestRarities } from "./TestWeights.ts";

/** The name of the row of the editor. */
const _name = "Weight Of Each Rarity";

/** What a test sets of the editor. */
interface IPageEditorProperties {
    /** Whether the editor is disabled. */
    readonly IsDisabled: boolean;

    /** Takes each new list. */
    readonly OnChange: (weights: readonly number[]) => void;
}

/** The editor with the weights of a first start, which takes each new list, as a page does. */
function PageEditor(properties: IPageEditorProperties): ReactNode {
    const { IsDisabled: isDisabled, OnChange: onChange } = properties;
    const [weights, setWeights] = useState(DefaultWeights);
    return <RarityWeights aria-label={_name} disabled={isDisabled} Least={0} Greatest={9999} Weights={weights}
        Rarities={TestRarities} Texts={EnglishTexts} OnChange={changed => {
            setWeights(changed);
            onChange(changed);
        }} />;
}

/** Draws the editor, and returns a function that gives the lists that it reported. */
function DrawEditor(isDisabled = false): () => readonly (readonly number[])[] {
    const onChange = mock.fn((weights: readonly number[]) => weights);
    render(<PageEditor IsDisabled={isDisabled} OnChange={onChange} />);
    return () => onChange.mock.calls.map(call => call.arguments[0]);
}

/** The box of the rarity. */
function Box(rarity: number): HTMLInputElement {
    return screen.getByRole<HTMLInputElement>("spinbutton", { name: `${_name}: Rarity ${String(rarity)}` });
}

/** Presses the key in the box of the rarity. */
function PressKey(rarity: number, key: string): void {
    const press: KeyboardEventInit = { key };
    fireEvent.keyDown(Box(rarity), press);
}

/** The height of the bar over each box, or null for a weight without one. */
function BarHeights(): readonly (string | null)[] {
    return Array.from(document.querySelectorAll(".weight-bar"),
        track => track.firstElementChild instanceof HTMLElement ? track.firstElementChild.style.height : null);
}

/** The mouse on the box of the rarity at the distance across from where the tests press. */
function At(rarity: number, distance: number): PointerPlace {
    return { target: Box(rarity), coords: { clientX: 100 + distance, clientY: 10 } };
}

afterEach(cleanup);

await test("the weights of the rarities stand in their order in a group of the name, each with its number", () => {
    DrawEditor();
    Assert.ok(screen.getByRole("group", { name: _name }));
    const boxes = screen.getAllByRole<HTMLInputElement>("spinbutton");
    Assert.deepEqual(boxes.map(box => box.getAttribute("aria-label")),
        TestRarities.map(rarity => `${_name}: Rarity ${String(rarity)}`));
    Assert.deepEqual(boxes.map(box => box.value), ["60", "60", "60", "25", "25", "10", "10", "5", "1", "1", "1"]);
    Assert.deepEqual([Box(20).getAttribute("aria-valuemin"), Box(20).getAttribute("aria-valuemax")], ["0", "9999"]);
});

await test("a new weight reports the whole list, and every bar goes by the greatest weight", () => {
    const reports = DrawEditor();
    TypeAtOnce(Box(20), "120");
    Assert.deepEqual(reports(), []);
    fireEvent.blur(Box(20));
    Assert.deepEqual(reports(), [[0, 60, 60, 60, 25, 25, 10, 10, 5, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 120]]);
    Assert.deepEqual([BarHeights()[0], BarHeights()[10]], ["50%", "100%"]);
});

await test("a weight of 0 has no bar", () => {
    const reports = DrawEditor();
    PressKey(10, "ArrowDown");
    Assert.equal(reports()[0]?.[10], 0);
    Assert.equal(BarHeights()[9], null);
    Assert.equal(BarHeights()[0], "100%");
});

await test("a number typed in one box and a drag of another one right after it both count", async () => {
    const reports = DrawEditor();
    const user = userEvent.setup();
    await user.click(Box(1));
    await user.keyboard("80");
    await user.pointer([{ keys: "[MouseLeft>]", ...At(2, 0) }, At(2, 12), "[/MouseLeft]"]);
    Assert.deepEqual(reports().map(weights => weights.slice(0, 4)), [[0, 80, 60, 60], [0, 80, 61, 60]]);
});

await test("a disabled editor shows every weight, and no input changes one", async () => {
    const reports = DrawEditor(true);
    Assert.equal(screen.getByRole("group").dataset.disabled, "true");
    Assert.deepEqual(TestRarities.map(rarity => Box(rarity).disabled), TestRarities.map(() => true));
    Assert.equal(Box(1).value, "60");
    PressKey(1, "ArrowUp");
    await userEvent.pointer([{ keys: "[MouseLeft>]", ...At(1, 0) }, At(1, 40), "[/MouseLeft]"]);
    Assert.equal(Box(1).value, "60");
    Assert.deepEqual(reports(), []);
});