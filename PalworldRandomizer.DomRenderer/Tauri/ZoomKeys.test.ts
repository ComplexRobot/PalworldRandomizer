import Assert from "node:assert/strict";
import { test } from "node:test";
import type { KeyPress } from "../UI/Shortcuts/KeyPress.ts";
import { NormalScale, ScaleAfter } from "./ZoomKeys.ts";

/** The press of the key with Control, unless told otherwise. */
function Press(key: string, code: string, held: Partial<KeyPress> = {}): KeyPress {
    return { key, code, ctrlKey: true, shiftKey: false, altKey: false, metaKey: false, ...held };
}

/** The scales of a page of the first scale after each of six presses of the key. */
function ScalesAfter(press: KeyPress, first: number): readonly number[] {
    return Array.from({ length: 6 }).reduce<readonly number[]>(
        scales => [...scales, ScaleAfter(press, scales.at(-1) ?? first, false) ?? NaN], []);
}

await test("plus enlarges the page step by step to its double, and minus shrinks it to its half", () => {
    Assert.deepEqual(ScalesAfter(Press("=", "Equal"), NormalScale), [1.1, 1.25, 1.5, 1.75, 2, 2]);
    Assert.deepEqual(ScalesAfter(Press("-", "Minus"), NormalScale), [0.9, 0.8, 0.75, 0.67, 0.5, 0.5]);
});

await test("zero gives the page its normal size, also where its key types a letter", () => {
    Assert.equal(ScaleAfter(Press("0", "Digit0"), 2, false), NormalScale);
    Assert.equal(ScaleAfter(Press("0", "Numpad0"), 0.5, false), NormalScale);
    Assert.equal(ScaleAfter(Press("\u00e0", "Digit0"), 2, false), NormalScale);
});

await test("plus counts on every keyboard, with Shift, as a key of its own and on the number pad", () => {
    Assert.equal(ScaleAfter(Press("+", "Equal", { shiftKey: true }), NormalScale, false), 1.1);
    Assert.equal(ScaleAfter(Press("+", "BracketRight"), NormalScale, false), 1.1);
    Assert.equal(ScaleAfter(Press("+", "NumpadAdd"), NormalScale, false), 1.1);
    Assert.equal(ScaleAfter(Press("=", "Digit0", { shiftKey: true }), NormalScale, false), 1.1);
});

await test("a Mac takes the keys with Command, and the other systems take them with Control", () => {
    const command = Press("=", "Equal", { ctrlKey: false, metaKey: true });
    Assert.equal(ScaleAfter(command, NormalScale, true), 1.1);
    Assert.equal(ScaleAfter(command, NormalScale, false), undefined);
    Assert.equal(ScaleAfter(Press("=", "Equal"), NormalScale, true), undefined);
});

await test("a key that types a character and another key with Control leave the size alone", () => {
    Assert.equal(ScaleAfter(Press("-", "Minus", { ctrlKey: false }), NormalScale, false), undefined);
    Assert.equal(ScaleAfter(Press("0", "Digit0", { altKey: true }), 2, false), undefined);
    Assert.equal(ScaleAfter(Press("1", "Digit1"), 2, false), undefined);
});