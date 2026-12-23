import Assert from "node:assert/strict";
import { test } from "node:test";
import type { KeyPress } from "../Shortcuts/KeyPress.ts";
import { RowAfterKey } from "./PopUpKeys.ts";

/** The places to which the key moves the focus from each row of a list of three. */
function Places(key: string, held: Partial<KeyPress> = {}): readonly (number | null)[] {
    const press: KeyPress = {
        key, code: key, ctrlKey: false, shiftKey: false, altKey: false, metaKey: false, ...held,
    };
    return [0, 1, 2].map(place => RowAfterKey(press, place, 3));
}

await test("Down and Tab go to the next row, and from the last row to the first", () => {
    Assert.deepEqual(Places("ArrowDown"), [1, 2, 0]);
    Assert.deepEqual(Places("Tab"), [1, 2, 0]);
});

await test("Up and Shift+Tab go to the row before, and from the first row to the last", () => {
    Assert.deepEqual(Places("ArrowUp"), [2, 0, 1]);
    Assert.deepEqual(Places("Tab", { shiftKey: true }), [2, 0, 1]);
});

await test("another key and a key held with Control, Alt or Meta move no focus", () => {
    Assert.deepEqual(Places("Escape"), [null, null, null]);
    Assert.deepEqual(Places("Tab", { ctrlKey: true }), [null, null, null]);
    Assert.deepEqual(Places("ArrowDown", { altKey: true }), [null, null, null]);
    Assert.deepEqual(Places("ArrowUp", { metaKey: true }), [null, null, null]);
});