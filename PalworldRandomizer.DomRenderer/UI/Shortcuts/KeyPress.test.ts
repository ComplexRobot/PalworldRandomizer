import Assert from "node:assert/strict";
import { test } from "node:test";
import { ChordOf, DropsText } from "./KeyPress.ts";
import { PressOf } from "./TestKeys.ts";

await test("a chord names the modifier keys in one order and then the key", () => {
    Assert.equal(ChordOf(PressOf("F5", "F5")), "F5");
    Assert.equal(ChordOf(PressOf("Tab", "Tab", { shiftKey: true, ctrlKey: true })), "Control+Shift+Tab");
    Assert.equal(ChordOf(PressOf("}", "BracketRight", { metaKey: true, shiftKey: true })), "Shift+Meta+BracketRight");
});

await test("a letter goes by the layout of the keyboard, or by its place where the layout is not Latin", () => {
    Assert.equal(ChordOf(PressOf("w", "KeyZ", { ctrlKey: true })), "Control+KeyW");
    Assert.equal(ChordOf(PressOf("\u0435", "KeyT", { ctrlKey: true })), "Control+KeyT");
});

await test("a digit goes by its place, also where its key types another character", () => {
    Assert.equal(ChordOf(PressOf("&", "Digit1", { ctrlKey: true })), "Control+Digit1");
});

await test("Control and Meta drop the text of a key unless Alt is held", () => {
    Assert.equal(DropsText(PressOf("q", "KeyQ", { ctrlKey: true })), true);
    Assert.equal(DropsText(PressOf("q", "KeyQ", { metaKey: true })), true);
    Assert.equal(DropsText(PressOf("@", "KeyQ", { ctrlKey: true, altKey: true })), false);
    Assert.equal(DropsText(PressOf("Q", "KeyQ", { shiftKey: true })), false);
});