import Assert from "node:assert/strict";
import { test } from "node:test";
import { ChordOf, DropsText, type KeyPress } from "./KeyChord.ts";

/** The press of the key with the modifier keys that are held. */
function Press(key: string, code: string, held: Partial<KeyPress> = {}): KeyPress {
    return { key, code, ctrlKey: false, shiftKey: false, altKey: false, metaKey: false, ...held };
}

await test("a chord names the modifier keys in one order and then the key", () => {
    Assert.equal(ChordOf(Press("F5", "F5")), "F5");
    Assert.equal(ChordOf(Press("Tab", "Tab", { shiftKey: true, ctrlKey: true })), "Control+Shift+Tab");
    Assert.equal(ChordOf(Press("}", "BracketRight", { metaKey: true, shiftKey: true })), "Shift+Meta+BracketRight");
});

await test("a letter goes by the layout of the keyboard, or by its place where the layout is not Latin", () => {
    Assert.equal(ChordOf(Press("w", "KeyZ", { ctrlKey: true })), "Control+KeyW");
    Assert.equal(ChordOf(Press("\u0435", "KeyT", { ctrlKey: true })), "Control+KeyT");
});

await test("a digit goes by its place, also where its key types another character", () => {
    Assert.equal(ChordOf(Press("&", "Digit1", { ctrlKey: true })), "Control+Digit1");
});

await test("Control and Meta drop the text of a key unless Alt is held", () => {
    Assert.equal(DropsText(Press("q", "KeyQ", { ctrlKey: true })), true);
    Assert.equal(DropsText(Press("q", "KeyQ", { metaKey: true })), true);
    Assert.equal(DropsText(Press("@", "KeyQ", { ctrlKey: true, altKey: true })), false);
    Assert.equal(DropsText(Press("Q", "KeyQ", { shiftKey: true })), false);
});