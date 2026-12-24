import Assert from "node:assert/strict";
import { test } from "node:test";
import type { KeyPress } from "../Shortcuts/KeyPress.ts";
import { PressOf } from "../Shortcuts/TestKeys.ts";
import { ClosesTab, FocusedPlace, MovedPlaces, MoveShortcuts } from "./TabKeys.ts";

/** Each modifier key alone, as a key press tells it. */
const _modifiers: readonly Partial<KeyPress>[] =
    [{ ctrlKey: true }, { shiftKey: true }, { altKey: true }, { metaKey: true }];

/** The press of the key with the modifier keys that are held. */
function Press(key: string, held: Partial<KeyPress> = {}): KeyPress {
    return PressOf(key, key, held);
}

/** The places to which the key moves the focus from each of three tabs. */
function Places(key: string): readonly (number | null)[] {
    return [0, 1, 2].map(place => FocusedPlace(Press(key), place, 3));
}

await test("Left and Right move the focus by one tab and go round the ends", () => {
    Assert.deepEqual(Places("ArrowRight"), [1, 2, 0]);
    Assert.deepEqual(Places("ArrowLeft"), [2, 0, 1]);
});

await test("Home and End move the focus to the first and the last tab, and another key moves none", () => {
    Assert.deepEqual(Places("Home"), [0, 0, 0]);
    Assert.deepEqual(Places("End"), [2, 2, 2]);
    Assert.deepEqual(Places("ArrowDown"), [null, null, null]);
});

await test("a key with a modifier key moves no focus and closes no tab", () => {
    _modifiers.forEach(held => {
        Assert.equal(FocusedPlace(Press("ArrowRight", held), 0, 3), null);
        Assert.equal(ClosesTab({ ...Press("Delete", held), repeat: false }), false);
    });
});

await test("Delete closes the tab, and a repeat of the held key closes none", () => {
    Assert.equal(ClosesTab({ ...Press("Delete"), repeat: false }), true);
    Assert.equal(ClosesTab({ ...Press("Delete"), repeat: true }), false);
    Assert.equal(ClosesTab({ ...Press("Enter"), repeat: false }), false);
});

await test("Command moves the tab on a Mac and Control elsewhere, each with an arrow and no other key", () => {
    [false, true].forEach(isMac => {
        const held: Partial<KeyPress> = isMac ? { metaKey: true } : { ctrlKey: true };
        const other: Partial<KeyPress> = isMac ? { ctrlKey: true } : { metaKey: true };
        const others: readonly Partial<KeyPress>[] =
            [{}, other, { ...held, shiftKey: true }, { ...held, altKey: true }];
        Assert.equal(MovedPlaces(Press("ArrowLeft", held), isMac), -1);
        Assert.equal(MovedPlaces(Press("ArrowRight", held), isMac), 1);
        Assert.equal(MovedPlaces(Press("ArrowUp", held), isMac), null);
        others.forEach(keys => {
            Assert.equal(MovedPlaces(Press("ArrowLeft", keys), isMac), null);
        });
    });
});

await test("a screen reader gets the keys that move the tab", () => {
    Assert.equal(MoveShortcuts(false), "Control+ArrowLeft Control+ArrowRight");
    Assert.equal(MoveShortcuts(true), "Meta+ArrowLeft Meta+ArrowRight");
});